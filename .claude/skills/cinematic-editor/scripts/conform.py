#!/usr/bin/env python3
"""conform.py: render an edit from the ORIGINAL media at full quality (proxies are only for looking and deciding).

  python3 conform.py EDL.json --project P --out exports/name.mp4 [--export 4k_vertical|4k_landscape|1080_vertical|1080_landscape|hdr_hlg_vertical]
                                                                 [--mezzanine-only] [--dry-run]
EDL.json:
  {"timeline": {"fps": 30},                      # optional; default = export preset fps
   "clips": [{"media": "<id | file name | path>", "in": 12.40, "out": 15.10,
              "reframe": "center|left|right|fit|x=0.62", "speed": 1.0, "audio": true}],
   "audio": [{"media": "ZOOM0001_LR.WAV", "at": 0.0, "in": 1.37, "gain_db": 0, "role": "dialogue|music|sfx"}]}

Times are in seconds of the clip, identical in proxy and original (the proxies keep the original timeline).
The render report states each step's real resolution: it never upscales or lowers quality silently, and it warns
when a request (for example a 4K vertical crop of 4K landscape) would need upscaling.
"""
import argparse, json, math, re, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from medialib import Workspace, run, ffmpeg_progress, assert_not_original, hms, human, fnum, ffpath

EXPORTS = {
    "4k_landscape":     dict(w=3840, h=2160, fps=30, codec="libx264", crf=16, preset="medium", maxrate="60M", pix="yuv420p", hdr=False),
    "4k_vertical":      dict(w=2160, h=3840, fps=30, codec="libx264", crf=16, preset="medium", maxrate="60M", pix="yuv420p", hdr=False),
    "1080_landscape":   dict(w=1920, h=1080, fps=30, codec="libx264", crf=16, preset="slow", maxrate="20M", pix="yuv420p", hdr=False),
    "1080_vertical":    dict(w=1080, h=1920, fps=30, codec="libx264", crf=16, preset="slow", maxrate="20M", pix="yuv420p", hdr=False),
    "hdr_hlg_vertical": dict(w=2160, h=3840, fps=30, codec="libx265", crf=18, preset="medium", maxrate="60M", pix="yuv420p10le", hdr=True),
    "hdr_hlg_landscape": dict(w=3840, h=2160, fps=30, codec="libx265", crf=18, preset="medium", maxrate="60M", pix="yuv420p10le", hdr=True),
}
TONEMAP = "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv"


def resolve(ws, ref):
    m = ws.media(ref)
    if not m:
        rows = ws.media(where="name like ?", args=(f"%{ref}%",))
        m = rows[0] if len(rows) == 1 else None
    if not m: sys.exit(f"clip not found in the project index: {ref}  (run ingest.py scan on its folder first)")
    if m["status"] not in ("ok", "warn"): sys.exit(f"{m['name']} is {m['status']}: {m['problem']}. {m['fix']}")
    return m


def frame_plan(m, ex, reframe):
    """Crop/scale/pad chain to the export frame from the ORIGINAL's display size. Returns (filters, note, upscale)."""
    sw, sh = m["disp_w"], m["disp_h"]; W, H = ex["w"], ex["h"]
    if reframe == "fit":
        s = min(W / sw, H / sh)
        return [f"scale={int(sw * s) // 2 * 2}:{int(sh * s) // 2 * 2}:flags=lanczos", f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black"], \
               f"fit {sw}x{sh} -> {int(sw * s)}x{int(sh * s)} inside {W}x{H}", s > 1.001
    tr = W / H
    if sw / sh > tr: cw, ch = int(round(sh * tr / 2) * 2), sh
    else: cw, ch = sw, int(round(sw / tr / 2) * 2)
    if isinstance(reframe, list):   # tracking crop: [[t, x], ...] (t relative to the clip's in-point), piecewise linear
        cx_px = [(float(t), float(x) * sw - cw / 2) for t, x in reframe]
        clamp = lambda e: f"max(0,min({sw - cw},{e}))"
        expr = f"{cx_px[-1][1]:.1f}"
        for (t0, x0), (t1, x1) in reversed(list(zip(cx_px, cx_px[1:]))):
            expr = f"if(lt(T,{t1:.3f}),{x0:.1f}+({x1 - x0:.1f})*(T-{t0:.3f})/{max(1e-3, t1 - t0):.3f},{expr})"
        expr = f"if(lt(T,{cx_px[0][0]:.3f}),{cx_px[0][1]:.1f},{expr})"
        cy = (sh - ch) // 2 // 2 * 2
        return [f"crop={cw}:{ch}:'{clamp(expr)}':{cy}", f"scale={W}:{H}:flags=lanczos"], \
               f"tracking crop {cw}x{ch} of {sw}x{sh} ({len(cx_px)} keys) -> {W}x{H} ({'UPSCALE x' if W / cw > 1.001 else 'downscale x'}{W / cw:.2f})", W / cw > 1.001
    x = {"center": 0.5, "left": 0.25, "right": 0.75}.get(reframe, None)
    if x is None:
        mm = re.match(r"x=([\d.]+)", reframe or ""); x = float(mm.group(1)) if mm else 0.5
    cx = int(min(max(0, x * sw - cw / 2), sw - cw)) // 2 * 2; cy = (sh - ch) // 2 // 2 * 2
    s = W / cw
    return [f"crop={cw}:{ch}:{cx}:{cy}", f"scale={W}:{H}:flags=lanczos"], f"crop {cw}x{ch} of {sw}x{sh} -> {W}x{H} ({'UPSCALE x' if s > 1.001 else 'downscale x'}{s:.2f})", s > 1.001


def conform(ws, edl, out, export, dry=False, mezz_only=False, allow_upscale=False):
    ex = dict(EXPORTS[export]); fps = edl.get("timeline", {}).get("fps", ex["fps"]); ex["fps"] = fps
    tmp = ws.out("renders/tmp", f"conform_{int(time.time())}"); tmp.mkdir(parents=True, exist_ok=True)
    report = [f"# Render report: {Path(out).name}", f"export preset {export}: {ex['w']}x{ex['h']} @ {fps} fps, {ex['codec']} {ex['pix']}, "
              f"{'HDR HLG BT.2020' if ex['hdr'] else 'SDR BT.709'}", "", "| # | source (ORIGINAL) | range | source format | frame | notes |", "|---|---|---|---|---|---|"]
    segs = []; warnings = []
    for i, c in enumerate(edl["clips"]):
        m = resolve(ws, c["media"]); a, b = float(c["in"]), float(c["out"]); sp = float(c.get("speed", 1.0))
        if b > (m["duration"] or 0) + 0.05: sys.exit(f"clip {i}: out {b} beyond {m['name']} duration {m['duration']:.2f}")
        m_eff = dict(m); precrop = []
        if c.get("precrop"):   # black bars baked into the footage: remove them first (display coordinates)
            pw, ph, px, py = (int(v) for v in c["precrop"].split(":")); precrop = [f"crop={pw}:{ph}:{px}:{py}"]; m_eff["disp_w"], m_eff["disp_h"] = pw, ph
        vf, note, up = frame_plan(m_eff, ex, c.get("reframe", "center"))
        vf = precrop + vf
        if up and c.get("upscale_ok"): note += " (source smaller than the export: unavoidable, accepted by the plan)"
        notes = [note] + ([f"removed baked-in bars -> {c['precrop']}"] if precrop else [])
        pz = float(c.get("punch", 1.0))
        if pz > 1.001:   # punch-in on the output frame (hides jump cuts); keeps headroom by anchoring a little above centre
            vf += [f"crop=trunc(iw/{pz}/2)*2:trunc(ih/{pz}/2)*2:(iw-iw/{pz})/2:(ih-ih/{pz})*0.35", f"scale={ex['w']}:{ex['h']}:flags=lanczos"]
            notes.append(f"punch-in x{pz:.2f}")
        if up and not c.get("upscale_ok"):
            warnings.append(f"clip {i} ({m['name']}): {note}. Reaching {ex['w']}x{ex['h']} needs upscaling; "
                            f"choose a 1080 export for native sharpness, or pass --allow-upscale.")
        pre = []
        if m["interlaced"]: pre.append("bwdif"); notes.append("deinterlaced")
        if m["hdr"] and not ex["hdr"]: pre.append(TONEMAP); notes.append(f"{m['hdr']} -> SDR tone-map (hable)")
        if "Apple Log" in (m["log_guess"] or "") and not ex["hdr"] and not c.get("keep_log"):
            import color as _color
            cube = Path(tmp) / "applelog_to_709.cube"
            if not cube.exists(): _color.write_input_cube(cube, "apple_log")
            pre.append(f"zscale=matrixin=2020_ncl:rangein=limited:range=full,format=gbrpf32le,lut3d=file='{ffpath(cube)}':interp=tetrahedral,zscale=matrix=709:range=limited")
            notes.append("Apple Log -> Rec.709 input transform (grade on top of this; keep_log:true to skip)")
        if not m["hdr"] and ex["hdr"]: notes.append("SDR source in HDR container (no fake HDR expansion)")
        sfps = m["fps_avg"] or 30
        if sp != 1.0: pre.append(f"setpts=PTS/{sp}"); notes.append(f"speed x{sp}")
        if abs(sfps * (1 / sp if sp else 1) - fps) > 0.05 and not (sp != 1.0 and abs(sfps * sp - fps) < 0.05):
            notes.append(f"{sfps:.3f} -> {fps} fps by timestamp" + (" (24->30 shows judder on pans)" if abs(sfps - 24) < 1 and fps == 30 else ""))
        post = [f"fps={fps}", "setsar=1"]
        if ex["hdr"]: post += [f"format={ex['pix']}"]
        else: post += ["format=yuv422p10le"]
        off = a - max(0.0, a - 3.0)
        vf = [v.replace("T", f"(t-{off:.3f})") if v.startswith("crop=") and "if(" in v else v for v in vf]
        chain = ",".join(pre + vf + post)
        seg = tmp / f"seg{i:03d}.mov"
        mezz_codec = ["-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le"] if not ex["hdr"] else \
                     ["-c:v", "libx265", "-preset", "fast", "-crf", "12", "-pix_fmt", ex["pix"], "-x265-params", "log-level=error:colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc"]
        has_a = (m["audio_streams"] or 0) > 0 and c.get("audio", True)
        pre_ss = max(0.0, a - 3.0)
        afilt = f"atempo={sp}" if sp != 1.0 and 0.5 <= sp <= 2 else "anull"
        cmd = ["ffmpeg", "-y", "-ss", f"{pre_ss:.3f}", "-i", m["path"], "-ss", f"{a - pre_ss:.3f}", "-t", f"{b - a:.3f}"]
        if not has_a: cmd += ["-f", "lavfi", "-t", f"{(b - a) / sp:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        cmd += ["-map", "0:v:0", "-map", "0:a:0" if has_a else "1:a:0", "-vf", chain, "-af", f"{afilt},aresample=48000", "-ac", "2",
                *mezz_codec, "-c:a", "pcm_s24le", "-t", f"{(b - a) / sp:.3f}", str(seg)]
        segs.append((seg, cmd, (b - a) / sp, m))
        report.append(f"| {i} | `{m['name']}` | {hms(a)}-{hms(b)} | {m['disp_w']}x{m['disp_h']} {m['fps_avg'] or 0:.2f}fps {m['vcodec']} {m['bit_depth']}-bit "
                      f"{(m['bitrate'] or 0) / 1e6:.0f}Mb/s{' ' + m['hdr'] if m['hdr'] else ''} | {ex['w']}x{ex['h']} | {'; '.join(notes)} |")
    if warnings and not allow_upscale:
        print("\n".join("WARNING: " + w for w in warnings)); print("Stopping before render: quality would be reduced silently. Re-run with --allow-upscale or another --export.")
        return None
    if dry:
        print("\n".join(report)); return None
    t0 = time.time()
    for k, (seg, cmd, d, m) in enumerate(segs):
        rc, err = ffmpeg_progress(cmd, d, f"seg {k} from original {m['name']}")
        if rc != 0: sys.exit(f"segment {k} failed: {err}")
    lst = tmp / "list.txt"; lst.write_text("".join(f"file '{Path(s[0]).as_posix().replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'\n" for s in segs))
    mezz = tmp / "mezzanine.mov"
    r = run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(mezz)])
    if r.returncode: sys.exit(r.stderr)
    total = sum(s[2] for s in segs)
    # b-roll cutaways: picture-only inserts over the timeline; the A-roll audio keeps playing underneath (L/J-cut friendly)
    if edl.get("broll"):
        inputs_b, chains, last = ["-i", str(mezz)], [], "[0:v]"
        for j, b in enumerate(edl["broll"]):
            m = resolve(ws, b["media"]); vf, note, up = frame_plan(m, ex, b.get("reframe", "center"))
            if up and not allow_upscale: warnings.append(f"broll {j} ({m['name']}): {note}")
            pre = (["bwdif"] if m["interlaced"] else []) + ([TONEMAP] if m["hdr"] and not ex["hdr"] else [])
            seg = tmp / f"broll{j:03d}.mov"; d = float(b["dur"]); a0 = float(b["in"]); ps = max(0.0, a0 - 3.0)
            rc, err = ffmpeg_progress(["ffmpeg", "-y", "-ss", f"{ps:.3f}", "-i", m["path"], "-ss", f"{a0 - ps:.3f}", "-t", f"{d:.3f}", "-map", "0:v:0",
                                       "-vf", ",".join(pre + vf + [f"fps={fps}", "setsar=1", "format=yuv422p10le" if not ex["hdr"] else f"format={ex['pix']}"]),
                                       "-an", "-c:v", "prores_ks", "-profile:v", "3", str(seg)], d, f"broll {j} from original {m['name']}")
            if rc != 0: sys.exit(f"broll {j} failed: {err}")
            at = float(b["at"]); inputs_b += ["-itsoffset", f"{at:.3f}", "-i", str(seg)]
            chains.append(f"{last}[{j + 1}:v]overlay=eof_action=pass:enable='between(t,{at:.3f},{at + d - 0.001:.3f})'[b{j}]"); last = f"[b{j}]"
            report.append(f"| B{j} | `{m['name']}` (b-roll, picture only) | {hms(a0)}-{hms(a0 + d)} at timeline {at:.2f}s | {m['disp_w']}x{m['disp_h']} | {ex['w']}x{ex['h']} | {note} |")
        if warnings and not allow_upscale:
            print("\n".join("WARNING: " + w for w in warnings)); print("Stopping: b-roll would be upscaled. Use --allow-upscale or another --export."); return None
        mezz2 = tmp / "mezzanine_broll.mov"
        r = run(["ffmpeg", "-y", "-v", "error", *inputs_b, "-filter_complex", ";".join(chains), "-map", last, "-map", "0:a",
                 "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le" if not ex["hdr"] else ex["pix"], "-c:a", "copy", "-t", f"{total:.3f}", str(mezz2)])
        if r.returncode: sys.exit(r.stderr[-800:])
        mezz = mezz2
    # extra audio layers (synced recorder audio, music)
    extra = edl.get("audio", [])
    out = Path(out); out = ws.out(*out.parts[-2:]) if not out.is_absolute() else out
    assert_not_original(out, ws)
    if mezz_only:
        shutil.copy(mezz, out.with_suffix(".mov")); print(f"mezzanine: {out.with_suffix('.mov')}"); return out.with_suffix(".mov")
    inputs = ["-i", str(mezz)]; fc = []; mix = ["[0:a]"]
    for j, x in enumerate(extra):
        m = resolve(ws, x["media"])
        if x.get("in") == "SYNC":   # use the measured offset: external time = camera time - offset
            k = int(x.get("sync_to", 0)); cm = resolve(ws, edl["clips"][k]["media"])
            row = ws.db.execute("select offset, confidence from sync where audio_id=? and media_id=?", (m["id"], cm["id"])).fetchone()
            if not row: sys.exit(f"no sync measured between {m['name']} and {cm['name']}: run ingest.py sync")
            x["in"] = round(float(edl["clips"][k]["in"]) - row["offset"], 4)
            x["at"] = sum((float(c["out"]) - float(c["in"])) / float(c.get("speed", 1)) for c in edl["clips"][:k])
            x["sync_note"] = f"synced to {cm['name']} (offset {row['offset']:+.3f}s, confidence {row['confidence']})"
        inputs += ["-ss", f"{max(0.0, float(x.get('in', 0))):.4f}", "-i", m["path"]]
        delay = int(round(float(x.get("at", 0)) * 1000))
        fc.append(f"[{j + 1}:a]aresample=48000,volume={float(x.get('gain_db', 0))}dB,adelay={delay}|{delay},apad[x{j}]"); mix.append(f"[x{j}]")
    if extra:
        # a synced recorder track marked "dialogue" replaces the camera's scratch audio
        cam = "[0:a]"
        if any(x.get("role") == "dialogue" for x in extra): fc.append("[0:a]volume=0[cam]"); cam = "[cam]"
        fc.append(cam + "".join(mix[1:]) + f"amix=inputs={len(mix)}:normalize=0:duration=first[aout]")
    vparams = ["-c:v", ex["codec"], "-preset", ex["preset"], "-crf", str(ex["crf"]), "-maxrate", ex["maxrate"], "-bufsize", str(int(ex["maxrate"][:-1]) * 2) + "M",
               "-pix_fmt", ex["pix"], "-g", str(int(fps * 2)), "-r", str(fps)]
    if ex["hdr"]:
        vparams += ["-tag:v", "hvc1", "-color_primaries", "bt2020", "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc",
                    "-x265-params", "log-level=error:colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc:hdr10_opt=0"]
    else:
        vparams += ["-profile:v", "high", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
    cmd = ["ffmpeg", "-y", *inputs] + (["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[aout]"] if extra else ["-map", "0:v", "-map", "0:a"]) + \
          vparams + ["-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", "-t", f"{total:.3f}", str(out)]
    rc, err = ffmpeg_progress(cmd, total, f"export {export}")
    if rc != 0: sys.exit(err)
    js = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(out)]).stdout)
    v = next(s for s in js["streams"] if s["codec_type"] == "video")
    report += ["", f"**output** `{out}`: {v['width']}x{v['height']} {v['r_frame_rate']} {v['codec_name']} {v['pix_fmt']} "
               f"{int(js['format']['bit_rate']) / 1e6:.1f} Mb/s, {float(js['format']['duration']):.2f}s, {human(int(js['format']['size']))}; "
               f"rendered in {time.time() - t0:.0f}s from originals (mezzanine: {'HEVC 10-bit HLG' if ex['hdr'] else 'ProRes 422 HQ 10-bit'})."]
    if extra: report.append("extra audio: " + ", ".join(f"{x['media']} at {x.get('at', 0)}s (in {x.get('in', 0)}s, {x.get('role', 'mix')}{', ' + x['sync_note'] if x.get('sync_note') else ''})" for x in extra))
    rp = out.with_suffix(".render.md"); rp.write_text("\n".join(report) + "\n"); print("\n".join(report))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edl"); ap.add_argument("--project", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--export", default="1080_vertical", choices=list(EXPORTS)); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--mezzanine-only", action="store_true"); ap.add_argument("--allow-upscale", action="store_true")
    a = ap.parse_args(); ws = Workspace(a.project)
    conform(ws, json.loads(Path(a.edl).read_text()), a.out, a.export, a.dry_run, a.mezzanine_only, a.allow_upscale)


if __name__ == "__main__":
    main()
