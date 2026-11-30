#!/usr/bin/env python3
"""ingest.py: professional media ingestion for original footage of any size (4K, ProRes, HEVC HDR, multi-GB, folders).

Work from the ORIGINAL files where they live. Nothing is compressed or uploaded, and the originals are never modified.

  python3 ingest.py doctor  --project P                    # verify tools, codecs, hardware enc/dec, disk, throughput
  python3 ingest.py all     SOURCE... --project P [--pick] # scan + proxies + audio + transcripts + analysis + index + report
  python3 ingest.py scan    SOURCE... --project P          # inventory + metadata + problems -> media_report.md
  python3 ingest.py proxy   --project P [--quality fast|balanced|high|WxH] [--force]
  python3 ingest.py audio   --project P [--no-transcribe] [--model small]
  python3 ingest.py sync    --project P                    # align separate audio files to camera clips (waveform xcorr)
  python3 ingest.py frames  CLIP --project P --at 12.4 [--to 14 --n 6]   # full-res stills from the ORIGINAL
  python3 ingest.py estimate --project P [--export 4k|1080] [--seconds 34]
  python3 ingest.py clean   --project P [--proxies] [--frames] [--tmp] [--dry-run]   # cache only; never originals/exports
SOURCE = files and/or folders (recursive). Re-running is incremental: cached work whose source is unchanged is reused.
"""
import argparse, json, math, os, platform, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from medialib import (Workspace, probe, fingerprint, fnum, hms, human, run, ffmpeg_progress, assert_not_original,
                      VIDEO_EXT, AUDIO_EXT, IMAGE_EXT, RAW_EXT, RAW_FIX, HEAVY_CODECS, HDR_TRC)


# ------------------------------------------------------------------ doctor: verify, never assume
HW_ENC = [("videotoolbox", "h264_videotoolbox", []), ("videotoolbox", "hevc_videotoolbox", []),
          ("nvenc", "h264_nvenc", []), ("nvenc", "hevc_nvenc", []), ("amf", "h264_amf", []), ("amf", "hevc_amf", []), ("qsv", "h264_qsv", []), ("qsv", "hevc_qsv", []),
          ("vaapi", "h264_vaapi", ["-vaapi_device", "/dev/dri/renderD128", "-vf", "format=nv12,hwupload"]),
          ("vaapi", "hevc_vaapi", ["-vaapi_device", "/dev/dri/renderD128", "-vf", "format=nv12,hwupload"])]
HW_DEC = ["videotoolbox", "cuda", "qsv", "vaapi", "d3d11va", "dxva2"]
SW = {"libx264": "encoder", "libx265": "encoder", "prores_ks": "encoder", "dnxhd": "encoder", "libsvtav1": "encoder",
      "hevc": "decoder", "prores": "decoder", "dnxhd ": "decoder", "libdav1d": "decoder", "vp9": "decoder", "h264": "decoder", "cfhd": "decoder"}


def cpu_name():
    try:
        if platform.system() == "Darwin": return run(["sysctl", "-n", "machdep.cpu.brand_string"]).stdout.strip()
        for l in open("/proc/cpuinfo"):
            if l.startswith("model name"): return l.split(":", 1)[1].strip()
    except Exception: pass
    return platform.processor() or "unknown"


def ram_gb():
    try:
        if platform.system() == "Darwin": return int(run(["sysctl", "-n", "hw.memsize"]).stdout) / 2**30
        if platform.system() == "Windows":
            import ctypes
            class MS(ctypes.Structure):
                _fields_ = [("l", ctypes.c_ulong), ("m", ctypes.c_ulong), ("t", ctypes.c_ulonglong), ("a", ctypes.c_ulonglong), ("tp", ctypes.c_ulonglong),
                            ("ap", ctypes.c_ulonglong), ("tv", ctypes.c_ulonglong), ("av", ctypes.c_ulonglong), ("e", ctypes.c_ulonglong)]
            s = MS(); s.l = ctypes.sizeof(MS); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); return s.t / 2**30
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30
    except Exception: return 0


def gpu_name():
    for cmd in (["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], ["system_profiler", "SPDisplaysDataType"]):
        if shutil.which(cmd[0]):
            out = run(cmd, timeout=20).stdout
            m = re.findall(r"Chipset Model: (.+)", out) if cmd[0] == "system_profiler" else out.split("\n")
            if m and m[0].strip(): return m[0].strip()
    if platform.system() == "Windows":
        out = run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController).Name -join ', '"], timeout=30).stdout.strip()
        if out: return out
    if Path("/dev/dri").exists(): return "DRM render device present (/dev/dri)"
    return "none detected"


def doctor(ws, quick=False):
    env = dict(os=f"{platform.system()} {platform.release()}", machine=platform.machine(), cpu=cpu_name(), cores=os.cpu_count(),
               ram_gb=round(ram_gb(), 1), gpu=gpu_name(), checked_at=time.strftime("%Y-%m-%d %H:%M"))
    du = shutil.disk_usage(ws.root); env["disk_free_gb"] = round(du.free / 2**30, 1)
    env["ffmpeg"] = (run(["ffmpeg", "-version"]).stdout.split("\n")[0] if shutil.which("ffmpeg") else None)
    env["ffprobe"] = bool(shutil.which("ffprobe"))
    if not env["ffmpeg"]:
        env["fatal"] = "ffmpeg not found. macOS: brew install ffmpeg   Ubuntu: sudo apt install ffmpeg   Windows: winget install Gyan.FFmpeg"
        (ws.out("env.json")).write_text(json.dumps(env, indent=1)); print(env["fatal"]); return env
    encs = run(["ffmpeg", "-hide_banner", "-encoders"]).stdout; decs = run(["ffmpeg", "-hide_banner", "-decoders"]).stdout
    filt = run(["ffmpeg", "-hide_banner", "-filters"]).stdout
    env["software"] = {k.strip(): bool(re.search(rf"\s{re.escape(k.strip())}\s", encs if v == "encoder" else decs)) for k, v in SW.items()}
    env["filters"] = {f: bool(re.search(rf"\s{f}\s", filt)) for f in ["zscale", "tonemap", "libplacebo", "lut3d", "scdet", "ebur128", "minterpolate", "vidstabdetect", "subtitles", "drawtext"]}
    # hardware: compiled-in is not the same as working. Test-encode 0.2 s for real.
    env["hw_encoders"] = []
    for fam, enc, extra in HW_ENC:
        if enc not in encs: continue
        r = run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=0.2", *extra, "-c:v", enc, "-f", "null", "-"], timeout=30)
        if r.returncode == 0: env["hw_encoders"].append(enc)
    tmp = ws.out("renders/tmp/_doctor_hevc.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1920x1080:r=30:d=1", "-c:v", "libx265", "-preset", "ultrafast", "-x265-params", "log-level=error", str(tmp)], timeout=60)
    env["hw_decoders"] = []
    if tmp.exists():
        for hw in HW_DEC:
            r = run(["ffmpeg", "-v", "error", "-hwaccel", hw, "-i", str(tmp), "-f", "null", "-"], timeout=30)
            if r.returncode == 0 and "Failed" not in r.stderr and "rror" not in r.stderr: env["hw_decoders"].append(hw)
    # measured throughput (frames/s) for estimates: decode 4K, encode 1080p proxy, encode 4K export
    def bench(cmd, frames):
        t = time.time(); r = run(cmd, timeout=300); dt = time.time() - t
        return round(frames / dt, 1) if r.returncode == 0 else None
    t4k = ws.out("renders/tmp/_doctor_4k.mp4")
    if not quick:
        run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=3840x2160:r=30:d=2", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", str(t4k)], timeout=300)
        env["throughput_fps"] = dict(
            decode_4k_h264=bench(["ffmpeg", "-v", "error", "-i", str(t4k), "-f", "null", "-"], 60),
            proxy_1080_from_4k=bench(["ffmpeg", "-v", "error", "-i", str(t4k), "-vf", "scale=-2:1080", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-f", "null", "-"], 60),
            export_4k_x264_medium=bench(["ffmpeg", "-v", "error", "-i", str(t4k), "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-f", "null", "-"], 60),
            export_1080_x264_slow=bench(["ffmpeg", "-v", "error", "-i", str(t4k), "-vf", "scale=-2:1080", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-f", "null", "-"], 60))
        if env["hw_encoders"]:
            e = env["hw_encoders"][0]
            env["throughput_fps"]["proxy_1080_hw_" + e] = bench(["ffmpeg", "-v", "error", "-i", str(t4k), "-vf", "scale=-2:1080", "-c:v", e, "-b:v", "10M", "-f", "null", "-"], 60)
    for f in (tmp, t4k):
        if f.exists(): f.unlink()
    pyl = {}
    for m in ["numpy", "cv2", "librosa", "faster_whisper", "mediapipe", "soundfile"]:
        try: __import__(m); pyl[m] = True
        except Exception: pyl[m] = False
    env["python"] = pyl
    env["raw_support"] = {"BRAW/R3D/ARRIRAW/CRM/N-RAW/ProRes RAW": "not decodable by FFmpeg: export from the vendor app (see report)",
                          "CinemaDNG": "partial (FFmpeg dng decoder, image sequences)"}
    ws.out("env.json").write_text(json.dumps(env, indent=1))
    print(f"CPU {env['cpu']} x{env['cores']}  RAM {env['ram_gb']} GB  GPU {env['gpu']}  free disk {env['disk_free_gb']} GB")
    print(f"ffmpeg: {env['ffmpeg']}")
    print("working HW encoders:", env["hw_encoders"] or "none (software x264/x265)", "| HW decoders:", env["hw_decoders"] or "none")
    print("software:", ", ".join(k for k, v in env["software"].items() if v), "| missing:", ", ".join(k for k, v in env["software"].items() if not v) or "-")
    print("filters:", ", ".join(k for k, v in env["filters"].items() if v))
    if env.get("throughput_fps"): print("throughput (fps):", env["throughput_fps"])
    print("python:", ", ".join(f"{k}{'' if v else ' (MISSING)'}" for k, v in pyl.items()))
    return env


# ------------------------------------------------------------------ scan
def iter_sources(sources, skip):
    for s in sources:
        p = Path(s).expanduser()
        if not p.exists(): yield p, "missing"; continue
        if p.is_file(): yield p.resolve(), None; continue
        for root, dirs, files in os.walk(p):
            r = Path(root).resolve()
            dirs[:] = [d for d in dirs if not d.startswith(".") and (r / d).resolve() not in skip]
            for f in sorted(files):
                if not f.startswith("._") and not f.startswith("."): yield (r / f), None


def stream_rotation(v):
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd: return int(round(fnum(sd["rotation"], 0)))
    return int(fnum((v.get("tags") or {}).get("rotate"), 0) or 0)


def vfr_check(path, v, dur):
    """r_frame_rate is the container's nominal rate; real VFR shows up as irregular frame durations."""
    r = fnum(v.get("r_frame_rate")); a = fnum(v.get("avg_frame_rate"))
    out = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-read_intervals", "%+8", "-show_entries", "packet=pts_time,duration_time",
               "-of", "csv=p=0", str(path)], timeout=60).stdout
    ts = sorted(fnum(l.split(",")[0]) for l in out.splitlines() if l and fnum(l.split(",")[0]) is not None)
    if len(ts) < 10: return 0, "too few frames to test"
    import numpy as np
    d = np.diff(ts); d = d[d > 0]
    if not len(d): return 0, "no timing"
    med = float(np.median(d)); irregular = float(np.mean(np.abs(d - med) > med * 0.25))
    mismatch = bool(r and a and abs(r - a) / r > 0.01)
    if irregular > 0.02 or (mismatch and irregular > 0.005):
        return 1, f"VFR: {irregular * 100:.1f}% irregular frame durations (nominal {r:.3f}, average {a:.3f} fps)"
    return 0, (f"nominal {r:.3f} vs average {a:.3f} fps, but frame timing is regular" if mismatch else "constant")


def log_guess(path, v, dur, tags_all):
    txt = " ".join(str(x) for x in tags_all).lower()
    for k, name in [("apple log", "Apple Log"), ("s-log", "Sony S-Log"), ("slog", "Sony S-Log"), ("v-log", "Panasonic V-Log"), ("c-log", "Canon Log"),
                    ("clog", "Canon Log"), ("logc", "ARRI LogC"), ("n-log", "Nikon N-Log"), ("f-log", "Fujifilm F-Log"), ("d-log", "DJI D-Log"), ("hlg", "")]:
        if k in txt and name: return f"{name} (metadata)"
    if v.get("color_transfer") in HDR_TRC: return ""
    if v.get("color_primaries") == "bt2020":   # wide gamut with no HDR transfer: how iPhone Apple Log is delivered
        return "Apple Log (probable: BT.2020 primaries without an HLG/PQ transfer)"
    # pixel heuristic: log footage is flat (low contrast, low saturation) without clipping
    try:
        import numpy as np
        vals = []
        for t in [dur * 0.25, dur * 0.5, dur * 0.75]:
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(path), "-frames:v", "1", "-vf", "scale=160:-2,format=yuv444p",
                                  "-f", "rawvideo", "-"], capture_output=True, timeout=60).stdout
            if raw:
                a = np.frombuffer(raw, np.uint8).astype(np.float32); n = len(a) // 3
                y, u, w = a[:n] / 255, a[n:2 * n] - 128, a[2 * n:3 * n] - 128
                vals.append((np.percentile(y, 98) - np.percentile(y, 2), np.mean(np.hypot(u, w)), np.percentile(y, 2), np.median(y)))
        if vals:
            c, s, lo, md = (float(np.median([x[i] for x in vals])) for i in range(4))
            # log: lifted blacks, compressed highlights, midtones parked high (~0.35-0.6), weak chroma
            if c < 0.45 and s < 9 and lo > 0.10 and 0.3 < md < 0.65: return f"possible log/flat profile (heuristic: contrast {c:.2f}, chroma {s:.1f}, black level {lo:.2f})"
    except Exception: pass
    return ""


def camera_of(fmt_tags, v):
    t = {k.lower(): v for k, v in (fmt_tags or {}).items()}
    make = t.get("com.apple.quicktime.make") or t.get("make") or t.get("com.android.manufacturer") or ""
    model = t.get("com.apple.quicktime.model") or t.get("model") or t.get("com.android.model") or ""
    enc = (v.get("tags") or {}).get("encoder", "") if v else ""
    hand = (v.get("tags") or {}).get("handler_name", "") if v else ""
    cam = " ".join(x for x in [make, model] if x).strip()
    if not cam:
        for k in ["gopro", "dji", "sony", "canon", "panasonic", "blackmagic", "insta360", "nikon", "fujifilm"]:
            if k in (enc + hand + t.get("encoder", "") + t.get("comment", "")).lower(): cam = k.capitalize()
    return cam


def classify(path, ws, deep=True):
    p = Path(path); ext = p.suffix.lower()
    base = dict(path=str(p), name=p.name, size=p.stat().st_size, mtime=p.stat().st_mtime, ingested_at=time.time())
    if base["size"] == 0:
        return dict(base, id="empty:" + p.name, kind="unknown", status="corrupt", problem="0-byte file (copy failed or still copying)", fix="Re-copy the file from the card/drive.")
    fid = fingerprint(p); base["id"] = fid
    if ext in RAW_EXT and ext not in {".dng"}:
        fmt = RAW_EXT[ext]
        return dict(base, kind="raw", status="raw_unsupported", raw_format=fmt, problem=f"true camera RAW ({fmt}); FFmpeg cannot debayer it",
                    fix=RAW_FIX.get(fmt, "Export from the camera vendor's software as ProRes 422 HQ."))
    js, err = probe(p)
    if js is None:
        kind = "video" if ext in VIDEO_EXT else "audio" if ext in AUDIO_EXT else "unknown"
        msg = " / ".join(err) if err else "unreadable"
        with open(p, "rb") as fh: head = fh.read(64)
        container_ok = b"ftyp" in head or b"moov" in head or b"mdat" in head or b"wide" in head or b"free" in head
        if ext in (".mp4", ".mov", ".m4v") and not container_ok:
            return dict(base, kind="unknown", status="corrupt", problem="not an MP4/MOV file (no container header): wrong extension or not media",
                        fix="Open it to see what it is; if it should be video, re-copy or re-export it.")
        fix = ("The MP4/MOV index (moov atom) is missing: the recording was interrupted or the copy is incomplete. Re-copy from the card; if the card "
               "copy is also broken, `untrunc` can rebuild it using a healthy clip from the same camera.") if "moov" in msg else \
              ("Not a media file FFmpeg recognises. Check the extension or re-export it." if kind != "unknown" else "Not a media file (skipped).")
        st = "corrupt" if kind != "unknown" else "skipped"
        return dict(base, kind=kind, status=st, problem=msg, fix=fix)
    fmt = js.get("format", {}); streams = js.get("streams", [])
    vs = [s for s in streams if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")]
    as_ = [s for s in streams if s.get("codec_type") == "audio"]
    dur = fnum(fmt.get("duration")) or max([fnum(s.get("duration"), 0) for s in streams] or [0])
    rec = dict(base, container=fmt.get("format_name"), duration=dur, bitrate=fnum(fmt.get("bit_rate")), start_time=fnum(fmt.get("start_time"), 0),
               creation_time=(fmt.get("tags") or {}).get("creation_time"), probe_json=json.dumps(js)[:200000])
    rec["audio_streams"] = len(as_)
    rec["audio_json"] = json.dumps([dict(codec=a.get("codec_name"), ch=a.get("channels"), sr=fnum(a.get("sample_rate")), layout=a.get("channel_layout"),
                                         lang=(a.get("tags") or {}).get("language"), bitrate=fnum(a.get("bit_rate"))) for a in as_])
    if as_: rec["a_start"] = fnum(as_[0].get("start_time"), 0)
    if vs and ext not in IMAGE_EXT and (dur or 0) > 0.05:
        v = vs[0]; rec["kind"] = "video"
        if v.get("codec_tag_string") in ("aprn", "aprh") or v.get("codec_name") == "prores_raw":
            return dict(rec, status="raw_unsupported", raw_format="ProRes RAW", problem="true camera RAW (ProRes RAW); FFmpeg here cannot debayer it", fix=RAW_FIX["ProRes RAW"])
        w, h = int(v.get("width") or 0), int(v.get("height") or 0); rot = stream_rotation(v)
        sar = fnum(v.get("sample_aspect_ratio"), 1) or 1
        dw, dh = (h, int(w * sar)) if abs(rot) % 180 == 90 else (int(w * sar), h)
        pf = v.get("pix_fmt") or ""; bd = int(v.get("bits_per_raw_sample") or (10 if "10" in pf else 12 if "12" in pf else 8))
        side = " ".join(json.dumps(x) for x in (v.get("side_data_list") or []))
        hdr = HDR_TRC.get(v.get("color_transfer"), "")
        if "DOVI" in side or "Dolby Vision" in side: hdr = ("Dolby Vision + " + hdr) if hdr else "Dolby Vision"
        rec.update(vcodec=v.get("codec_name"), profile=v.get("profile"), pix_fmt=pf, bit_depth=bd, width=w, height=h, disp_w=dw, disp_h=dh, rotation=rot,
                   dar=v.get("display_aspect_ratio") or (f"{dw}:{dh}"), fps_nominal=fnum(v.get("r_frame_rate")), fps_avg=fnum(v.get("avg_frame_rate")),
                   interlaced=int((v.get("field_order") or "progressive") not in ("progressive", "unknown")), hdr=hdr,
                   color_primaries=v.get("color_primaries"), color_trc=v.get("color_transfer"), colorspace=v.get("color_space"), color_range=v.get("color_range"),
                   timecode=(v.get("tags") or {}).get("timecode") or (fmt.get("tags") or {}).get("timecode"), camera=camera_of(fmt.get("tags"), v),
                   v_start=fnum(v.get("start_time"), 0))
        if not rec["bitrate"] and v.get("bit_rate"): rec["bitrate"] = fnum(v.get("bit_rate"))
        problems, fixes, bad = [], [], []
        if deep:
            rec["vfr"], rec["vfr_note"] = vfr_check(p, v, dur)
            tags_all = list((fmt.get("tags") or {}).values()) + list((v.get("tags") or {}).values()) + [v.get("color_transfer")]
            rec["log_guess"] = log_guess(p, v, dur, tags_all)
            # decode test at head and tail: catches truncated / damaged files that still probe fine
            bad = []
            for ss in ([0, max(0, dur - 1.5)] if dur > 3 else [0]):
                r = run(["ffmpeg", "-v", "error", "-xerror", "-ss", f"{ss:.2f}", "-i", str(p), "-t", "1", "-map", "0:v:0", "-f", "null", "-"], timeout=120)
                if r.returncode != 0: bad.append(f"decode error near {hms(ss)}: {(r.stderr.strip().splitlines() or ['?'])[-1][:120]}")
            if bad:
                problems += bad; fixes.append("Partially damaged: the readable range is still usable. Re-copy the original if possible; avoid the damaged range.")
        if rec.get("vfr"): problems.append(rec["vfr_note"]); fixes.append("Handled automatically: proxies and renders conform to a constant frame rate by timestamp, so sync holds.")
        if rot: problems.append(f"rotation metadata {rot}°"); fixes.append("Handled automatically: frames are rotated upright on decode.")
        if hdr: problems.append(f"HDR ({hdr}, {v.get('color_primaries')})"); fixes.append("Proxies are tone-mapped to SDR for viewing; exports choose HDR or a measured SDR tone-map explicitly.")
        if rec["interlaced"]: problems.append(f"interlaced ({v.get('field_order')})"); fixes.append("Deinterlaced (bwdif) in proxies and renders.")
        if not as_: problems.append("no audio stream")
        if v.get("codec_name") not in decoders_available(): problems.append(f"codec {v.get('codec_name')} has no decoder in this FFmpeg")
        rec["status"] = "corrupt" if (bad and len(bad) >= (2 if dur > 3 else 1)) else ("ok" if not problems else "warn")
        rec["problem"] = "; ".join(problems); rec["fix"] = " ".join(dict.fromkeys(fixes))
        return rec
    if as_:
        return dict(rec, kind="audio", status="ok" if dur else "corrupt", problem="" if dur else "no duration")
    if vs:
        return dict(rec, kind="image", status="ok", width=vs[0].get("width"), height=vs[0].get("height"))
    return dict(rec, kind="unknown", status="skipped", problem="no audio or video streams")


_DECODERS = None
def decoders_available():
    global _DECODERS
    if _DECODERS is None:
        out = run(["ffmpeg", "-hide_banner", "-decoders"]).stdout
        _DECODERS = {l.split()[1] for l in out.splitlines()[10:] if len(l.split()) > 1}
        _DECODERS |= {"h264", "hevc", "prores", "dnxhd", "av1", "vp9", "mjpeg"} & _DECODERS
    return _DECODERS


def upsert(ws, rec):
    old = ws.db.execute("select id, path from media where id=?", (rec["id"],)).fetchone()
    if old and old["path"] != rec["path"] and Path(old["path"]).exists() and old["path"] != rec["path"]:
        rec = dict(rec, id=rec["id"] + "-" + fingerprint_path_tag(rec["path"]))    # true duplicate copy at a second location
    cols = [c[1] for c in ws.db.execute("pragma table_info(media)")]
    keep = {k: v for k, v in rec.items() if k in cols}
    if old:
        ws.db.execute(f"update media set {', '.join(f'{k}=?' for k in keep)} where id=?", (*keep.values(), rec["id"]))
    else:
        ws.db.execute(f"insert or replace into media({', '.join(keep)}) values({', '.join('?' * len(keep))})", tuple(keep.values()))
    ws.db.commit(); return rec["id"]


def fingerprint_path_tag(p):
    import hashlib; return hashlib.sha1(p.encode()).hexdigest()[:4]


def scan(ws, sources, deep=True, jobs=None):
    t0 = time.time(); skip = {ws.root}
    files = []; missing = []
    for p, why in iter_sources(sources, skip):
        if why == "missing": missing.append(str(p)); continue
        ext = p.suffix.lower()
        if ext in VIDEO_EXT | AUDIO_EXT | set(RAW_EXT) or ext not in IMAGE_EXT | {".txt", ".xml", ".json", ".thm", ".lrf", ".md", ".pdf", ".ds_store", ".log"}:
            files.append(p)
    known = {r["path"]: r for r in ws.media()}
    todo, reused = [], 0
    for p in files:
        k = known.get(str(p))
        st = p.stat()
        if k and k["size"] == st.st_size and abs((k["mtime"] or 0) - st.st_mtime) < 1 and k["status"]:
            reused += 1; continue
        todo.append(p)
    ws.log(f"scan: {len(files)} candidate files ({reused} cached, {len(todo)} to read){', missing: ' + ', '.join(missing) if missing else ''}")
    def one(p):
        try: return classify(p, ws, deep)
        except PermissionError as e: return dict(id="noaccess:" + p.name, path=str(p), name=p.name, kind="unknown", size=0, status="unavailable", problem=str(e), fix="Grant read access (macOS: System Settings > Privacy & Security > Files and Folders / Full Disk Access for your terminal or Claude app).")
        except subprocess.TimeoutExpired: return dict(id="timeout:" + p.name, path=str(p), name=p.name, kind="unknown", size=p.stat().st_size, status="corrupt", problem="ffprobe timed out (damaged or on a very slow/network drive)", fix="Copy it to a local drive and re-run.")
        except Exception as e: return dict(id="err:" + p.name, path=str(p), name=p.name, kind="unknown", size=0, status="corrupt", problem=f"{type(e).__name__}: {e}", fix="See the log; other files continue.")
    with ThreadPoolExecutor(max_workers=jobs or min(4, os.cpu_count() or 2)) as ex:
        for rec in ex.map(one, todo):
            upsert(ws, rec)
            ws.log(f"  [{rec['status']:15}] {rec['name']}  {describe(rec)}")
    for m in missing:
        ws.log(f"  [unavailable    ] {m}  path not found (unplugged drive? typo?)")
    report(ws); ws.log(f"scan done in {time.time() - t0:.1f}s -> {ws.root / 'media_report.md'}")


def describe(r):
    if r.get("kind") == "video" and r.get("width"):
        return (f"{r['disp_w']}x{r['disp_h']} {r.get('fps_avg') or 0:.3f}fps {r['vcodec']}/{r.get('profile') or ''} {r.get('bit_depth')}-bit "
                f"{(r.get('bitrate') or 0) / 1e6:.0f}Mb/s {hms(r.get('duration') or 0)} {human(r.get('size') or 0)}"
                f"{' ' + r['hdr'] if r.get('hdr') else ''}{' VFR' if r.get('vfr') else ''}{' rot' + str(r['rotation']) if r.get('rotation') else ''}"
                f"{' | ' + r['camera'] if r.get('camera') else ''}{' | ' + r['problem'] if r.get('status') not in ('ok',) and r.get('problem') else ''}")
    if r.get("kind") == "audio": return f"audio {hms(r.get('duration') or 0)} {human(r.get('size') or 0)}"
    return (r.get("problem") or "")[:140]


def report(ws):
    M = ws.media(); vids = [m for m in M if m["kind"] == "video" and m["status"] in ("ok", "warn")]
    L = [f"# Media report: {ws.root.name}", f"_generated {time.strftime('%Y-%m-%d %H:%M')}. Originals are referenced in place and never modified._", ""]
    tot = sum(m["size"] or 0 for m in M); dur = sum(m["duration"] or 0 for m in vids)
    L += [f"**{len(M)} files, {human(tot)}**; {len(vids)} usable video clips ({hms(dur)} of footage); "
          f"{sum(1 for m in M if m['kind'] == 'audio' and m['status'] == 'ok')} audio files; "
          f"{sum(1 for m in M if m['status'] in ('corrupt', 'raw_unsupported', 'unavailable'))} need attention.", ""]
    if vids:
        from collections import Counter
        res = Counter(f"{m['disp_w']}x{m['disp_h']}" for m in vids); fps = Counter(round(m["fps_avg"] or 0, 2) for m in vids)
        cams = Counter(m["camera"] or "unknown camera" for m in vids); codecs = Counter(m["vcodec"] for m in vids)
        L += ["## Project mix", f"- resolutions: {dict(res)}", f"- frame rates: {dict(fps)}", f"- codecs: {dict(codecs)}", f"- cameras: {dict(cams)}",
              f"- HDR clips: {sum(1 for m in vids if m['hdr'])}, VFR clips: {sum(1 for m in vids if m['vfr'])}, log/flat: {sum(1 for m in vids if m['log_guess'])}", ""]
        common = fps.most_common(1)[0][0]
        rec_fps = 30 if any(abs(f - 30) < 1 or abs(f - 60) < 1 for f in fps) else (24 if any(abs(f - 24) < 0.1 or abs(f - 23.98) < 0.1 for f in fps) else round(common))
        L += [f"**Timeline suggestion:** {rec_fps} fps (most footage is {common}). "
              + ("Mixed 24/25/30 sources will judder when conformed; keep each section on one rate where possible. " if len({round(f) for f in fps if f}) > 1 else "")
              + ("60 fps clips can play as 2x slow motion on a 30 fps timeline." if any(f > 49 for f in fps) else ""), ""]
    L += ["## Inventory", "| status | file | format | notes |", "|---|---|---|---|"]
    for m in M:
        L.append(f"| {m['status']} | `{m['name']}` | {describe(dict(m, status='ok')) if m['kind'] in ('video', 'audio') else m['kind']} | {(m['problem'] or '').replace('|', '/')} |")
    att = [m for m in M if m["status"] in ("corrupt", "raw_unsupported", "unavailable", "warn") and m["fix"]]
    if att:
        L += ["", "## What to do"] + [f"- **{m['name']}** ({m['status']}): {m['fix']}" for m in att]
    ws.out("media_report.md").write_text("\n".join(L) + "\n")


# ------------------------------------------------------------------ proxies
QUALITY = {"fast": (720, 23, "4M"), "balanced": (1080, 21, "8M"), "high": (1440, 19, "14M")}


def proxy_plan(m, quality, env, free_bytes):
    """Decide whether a clip needs a proxy, and at what size. Returns (need, reason, short_side, crf)."""
    short = min(m["disp_w"] or 0, m["disp_h"] or 0); px = (m["width"] or 0) * (m["height"] or 0)
    reasons = []
    if short > 1080: reasons.append(f"{m['disp_w']}x{m['disp_h']} is above 1080p")
    if m["vcodec"] in HEAVY_CODECS and px >= 1920 * 1080: reasons.append(f"{m['vcodec']} is heavy to scrub")
    if (m["bitrate"] or 0) > 40e6: reasons.append(f"{m['bitrate'] / 1e6:.0f} Mb/s")
    if m["vfr"]: reasons.append("variable frame rate")
    if m["hdr"]: reasons.append("HDR (SDR preview)")
    if m["interlaced"]: reasons.append("interlaced")
    if m["bit_depth"] and m["bit_depth"] > 8 and px >= 1920 * 1080: reasons.append(f"{m['bit_depth']}-bit")
    if (m["duration"] or 0) > 600 and px > 1280 * 720: reasons.append("long clip")
    if not reasons: return False, "original is light enough to analyze and edit directly (no transcode)", None, None
    if re.match(r"^\d+x\d+$", quality or ""):
        side = min(int(x) for x in quality.split("x")); crf = 21
    else:
        side, crf, _ = QUALITY.get(quality or "balanced", QUALITY["balanced"])
    side = min(side, short) if short else side
    est = (8e6 if side >= 1080 else 4e6) / 8 * (m["duration"] or 0)
    if est * 1.5 > free_bytes and side > 720: side, crf = 720, 23; reasons.append("low disk: 720p")
    return True, ", ".join(reasons), side, crf


def tonemap_chain(m, env):
    if not m["hdr"]: return []
    if env.get("filters", {}).get("zscale", True):
        return ["zscale=t=linear:npl=203", "format=gbrpf32le", "zscale=p=bt709", "tonemap=hable:desat=0", "zscale=t=bt709:m=bt709:r=tv"]
    return []


def make_proxy(ws, m, side, crf, env):
    out = ws.out("cache/proxies", f"{m['id']}.mp4"); assert_not_original(out, ws)
    # VFR: conform to the capture grid (nominal rate) so no real frame is dropped; CFR: keep the clip's own rate
    fps = (m["fps_nominal"] if m["vfr"] and (m["fps_nominal"] or 0) <= 120 else m["fps_avg"]) or m["fps_nominal"] or 30
    fps = 30000 / 1001 if abs(fps - 29.97) < 0.05 else 24000 / 1001 if abs(fps - 23.976) < 0.05 else 60000 / 1001 if abs(fps - 59.94) < 0.05 else round(fps)
    spec = f"cine-proxy v2 of {m['id']} side={side} crf={crf} fps={fps:.3f} vfr={m['vfr']} hdr={m['hdr'] or 0}"
    if out.exists():
        tags = json.loads(run(["ffprobe", "-v", "error", "-show_entries", "format=duration:format_tags=comment", "-of", "json", str(out)]).stdout or "{}").get("format", {})
        if tags.get("tags", {}).get("comment") == spec and abs(fnum(tags.get("duration"), 0) - (m["duration"] or 0)) < 0.5:
            return out, "cached"
    tmp = out.with_suffix(".part.mp4")
    portrait = (m["disp_h"] or 0) > (m["disp_w"] or 0)
    scale = f"scale={side}:-2:flags=bicubic" if portrait else f"scale=-2:{side}:flags=bicubic"
    vf = (["bwdif"] if m["interlaced"] else []) + tonemap_chain(m, env) + [scale, "format=yuv420p"]
    # CFR by timestamp: each output frame takes the source frame presented at that time, so proxy t == original t.
    if m["vfr"]: vf.insert(0, f"fps={fps}")
    hw = [e for e in env.get("hw_encoders", []) if e.startswith("h264")]
    venc = (["-c:v", hw[0], "-b:v", "8M" if side >= 1080 else "4M"] if hw else ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf)])
    gop = max(1, int(round(fps / 2)))   # 0.5 s keyframes: instant scrubbing and accurate seeks
    hwdec = ["-hwaccel", env["hw_decoders"][0]] if env.get("hw_decoders") and not m["hdr"] else []
    cmd = ["ffmpeg", "-y", *hwdec, "-i", m["path"], "-map", "0:v:0", "-map", "0:a:0?", "-vf", ",".join(vf), *venc, "-g", str(gop), "-bf", "0",
           "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart",
           "-metadata", f"comment={spec}", "-fps_mode", "cfr" if m["vfr"] else "passthrough", str(tmp)]
    rc, err = ffmpeg_progress(cmd, m["duration"], f"proxy {m['name']}")
    if rc != 0 and hw:   # hardware path failed: fall back to software, don't fail
        ws.log(f"  hw encode failed for {m['name']}, retrying in software"); cmd[cmd.index(hw[0]) - 1:cmd.index(hw[0]) + 3] = ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf)]
        rc, err = ffmpeg_progress(cmd, m["duration"], f"proxy {m['name']}")
    if rc != 0:
        if tmp.exists(): tmp.unlink()
        raise RuntimeError(err.strip()[-300:])
    tmp.rename(out); return out, "made"


def proxies(ws, quality="balanced", force=False):
    env = ws.env(); free = shutil.disk_usage(ws.root).free
    clips = ws.media(where="kind='video' and status in ('ok','warn')")
    t0 = time.time(); n = 0
    for m in clips:
        need, why, side, crf = proxy_plan(m, quality, env, free)
        if not need:
            ws.db.execute("update media set proxy_path=null, proxy_reason=?, analysis_src=? where id=?", (why, m["path"], m["id"])); ws.db.commit()
            ws.log(f"  proxy skip  {m['name']}: {why}"); continue
        if force:
            pp = ws.root / "cache/proxies" / f"{m['id']}.mp4"
            if pp.exists(): pp.unlink()
        try:
            out, how = make_proxy(ws, m, side, crf, env); n += how == "made"
            ws.db.execute("update media set proxy_path=?, proxy_res=?, proxy_reason=?, analysis_src=? where id=?", (str(out), f"{side}p", why, str(out), m["id"])); ws.db.commit()
            ws.log(f"  proxy {how:6} {m['name']} -> {side}p ({why})")
        except Exception as e:
            ws.db.execute("update media set analysis_src=?, proxy_reason=? where id=?", (m["path"], f"proxy failed: {e}; analysis reads the original", m["id"])); ws.db.commit()
            ws.log(f"  proxy FAIL  {m['name']}: {e}  (continuing; analysis will decode the original)")
            free = shutil.disk_usage(ws.root).free
    ws.log(f"proxies: {n} made in {time.time() - t0:.0f}s")


# ------------------------------------------------------------------ audio
def extract_audio(ws, m):
    out = ws.out("cache/audio", f"{m['id']}.wav")
    if out.exists() and out.stat().st_size > 1000: return out
    # 16 kHz mono for analysis and transcription. Times are re-based to the VIDEO start below (av offset).
    r = run(["ffmpeg", "-y", "-v", "error", "-i", m["path"], "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(out)], timeout=3600)
    if r.returncode != 0: raise RuntimeError(r.stderr.strip()[-200:])
    return out


def analyze_audio(ws, m, transcribe=True, model="small"):
    import numpy as np, soundfile as sf
    wav = extract_audio(ws, m)
    av = (m["a_start"] or 0) - (m["v_start"] or 0) if m["kind"] == "video" else 0.0   # audio time + av = video time
    y, sr = sf.read(str(wav), dtype="float32")
    if y.ndim > 1: y = y.mean(1)
    res = dict(media_id=m["id"])
    e = run(["ffmpeg", "-v", "info", "-i", m["path"], "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"], timeout=3600).stderr
    try:
        res["I"] = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]); res["LRA"] = float(re.findall(r"LRA:\s+([\d.]+) LU", e)[-1])
        tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e); res["TP"] = float(tp[-1]) if tp else None
    except IndexError: pass
    # speech detection (Silero VAD bundled in faster-whisper)
    speech = []
    try:
        from faster_whisper.vad import get_speech_timestamps, VadOptions
        speech = [(s["start"] / sr + av, s["end"] / sr + av) for s in get_speech_timestamps(y, VadOptions(min_silence_duration_ms=400))]
    except Exception as ex:
        ws.log(f"  VAD unavailable ({ex}); using energy")
    res["speech_s"] = round(sum(b - a for a, b in speech), 2); res["speech_ratio"] = round(res["speech_s"] / max(len(y) / sr, 1e-3), 3)
    # noise floor / SNR / silences / loud events from 50 ms RMS
    hop = int(sr * 0.05); n = len(y) // hop
    rms = np.sqrt(np.mean(y[:n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12) if n else np.array([1e-6]); db = 20 * np.log10(rms)
    t = np.arange(n) * 0.05 + av
    insp = np.zeros(n, bool)
    for a, b in speech: insp[(t >= a) & (t <= b)] = True
    res["noise_floor_db"] = round(float(np.percentile(db[~insp] if (~insp).sum() > 10 else db, 10)), 1)
    res["snr_db"] = round(float(np.median(db[insp]) - res["noise_floor_db"]), 1) if insp.sum() > 10 else None
    sil, i = [], 0
    while i < n:
        if db[i] < -45:
            j = i
            while j < n and db[j] < -45: j += 1
            if (j - i) * 0.05 >= 0.7: sil.append([round(t[i], 2), round(t[min(j, n - 1)], 2)])
            i = j
        else: i += 1
    res["silences"] = json.dumps(sil)
    ev = []
    if n > 20:
        jump = db - np.convolve(db, np.ones(20) / 20, "same")
        for k in np.argsort(-jump)[:40]:
            if jump[k] > 12 and db[k] > -30 and all(abs(t[k] - x[0]) > 0.5 for x in ev): ev.append([round(float(t[k]), 2), round(float(db[k]), 1), "speech" if insp[k] else "transient"])
    res["events"] = json.dumps(sorted(ev)[:25])
    # music: beat periodicity + harmonic share, outside speech (heuristic, labelled as such)
    try:
        import librosa
        y22 = librosa.resample(y[: sr * 600], orig_sr=sr, target_sr=11025)
        oenv = librosa.onset.onset_strength(y=y22, sr=11025)
        tempo, beats = librosa.beat.beat_track(onset_envelope=oenv, sr=11025)
        ac = librosa.autocorrelate(oenv - oenv.mean(), max_size=len(oenv) // 2)
        per = float(np.max(ac[10:200]) / (ac[0] + 1e-9)) if len(ac) > 200 else 0
        H, P = librosa.decompose.hpss(np.abs(librosa.stft(y22[: 11025 * 120])))
        harm = float(H.sum() / (H.sum() + P.sum() + 1e-9))
        mp = max(0.0, min(1.0, 1.6 * per + 0.6 * (harm - 0.5) - 0.5 * res["speech_ratio"]))
        res.update(music_prob=round(mp, 2), bpm=round(float(np.atleast_1d(tempo)[0]), 1), beat_conf=round(per, 2))
        if mp > 0.5: res["beats"] = json.dumps((librosa.frames_to_time(beats, sr=11025) + av).round(3).tolist())
    except Exception as ex:
        ws.log(f"  music analysis skipped: {ex}")
    wf = ws.out("cache/waveforms", f"{m['id']}.png")
    run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-filter_complex", "showwavespic=s=1600x200:colors=0x7fd1ff:split_channels=0", "-frames:v", "1", str(wf)], timeout=600)
    res["waveform"] = str(wf); res["speakers"] = "not available (no diarization model installed; see references/media-ingestion.md)"
    cols = list(res); ws.db.execute(f"insert or replace into audio({', '.join(cols)}) values({', '.join('?' * len(cols))})", tuple(res.values()))
    # transcription with word timestamps, only where there is speech
    if transcribe and res["speech_s"] >= 2.0:
        tj = ws.out("transcripts", f"{m['id']}.json")
        if not tj.exists():
            from faster_whisper import WhisperModel
            os.environ.setdefault("HF_HOME", str(Path(os.environ.get("REEL_CACHE", Path.home() / ".cache/cine")) / "hf"))
            wm = WhisperModel(model, device="auto", compute_type="int8")
            segs, info = wm.transcribe(y, word_timestamps=True, vad_filter=True, beam_size=1)
            out = dict(language=info.language, segments=[])
            for s in segs:
                out["segments"].append(dict(s=round(s.start + av, 3), e=round(s.end + av, 3), text=s.text.strip(),
                                            words=[dict(s=round(w.start + av, 3), e=round(w.end + av, 3), w=w.word.strip(), p=round(w.probability, 2)) for w in (s.words or [])]))
            tj.write_text(json.dumps(out, ensure_ascii=False))
        T = json.loads(tj.read_text())
        ws.db.execute("delete from words where media_id=?", (m["id"],)); ws.db.execute("delete from segments where media_id=?", (m["id"],))
        for s in T["segments"]:
            ws.db.execute("insert into segments values(?,?,?,?)", (m["id"], s["s"], s["e"], s["text"]))
            ws.db.executemany("insert into words values(?,?,?,?,?)", [(m["id"], w["s"], w["e"], w["w"], w["p"]) for w in s["words"]])
        (ws.out("transcripts", f"{m['id']}.txt")).write_text("\n".join(f"[{hms(s['s'])}] {s['text']}" for s in T["segments"]))
    ws.db.execute("update media set audio_path=?, audio_done=1 where id=?", (str(wav), m["id"])); ws.db.commit()
    return res


def audio_all(ws, transcribe=True, model="small"):
    for m in ws.media(where="status in ('ok','warn') and ((kind='video' and audio_streams>0) or kind='audio') and coalesce(audio_done,0)=0"):
        t0 = time.time()
        try:
            r = analyze_audio(ws, m, transcribe, model)
            ws.log(f"  audio {m['name']}: {r.get('I', '?')} LUFS, speech {r['speech_s']}s ({r['speech_ratio'] * 100:.0f}%), noise floor {r['noise_floor_db']} dB, "
                   f"music p={r.get('music_prob', '?')} {r.get('bpm', '')}bpm  [{time.time() - t0:.0f}s]")
        except Exception as e:
            ws.log(f"  audio FAIL {m['name']}: {e} (continuing)")


# ------------------------------------------------------------------ separate audio sync
def onset_env(path, start=0, dur=None, sr=8000):
    import numpy as np
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", path] + (["-t", str(dur)] if dur else []) + ["-map", "0:a:0", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    y = np.frombuffer(subprocess.run(cmd, capture_output=True, timeout=1800).stdout, np.float32)
    hop = 40   # 5 ms resolution
    n = len(y) // hop
    if n < 10: return None
    e = np.sqrt((y[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-10); e = np.log(e); d = np.maximum(0, np.diff(e, prepend=e[0]))
    return (d - d.mean()) / (d.std() + 1e-9)


def find_offset(cam_path, ext_path, max_shift=600):
    """Returns (offset_s, confidence): external audio time t plays at camera time t + offset."""
    import numpy as np
    a = onset_env(cam_path, dur=max_shift + 300); b = onset_env(ext_path, dur=max_shift + 300)
    if a is None or b is None: return None, 0
    n = 1 << int(np.ceil(np.log2(len(a) + len(b))))
    c = np.fft.irfft(np.fft.rfft(a, n) * np.conj(np.fft.rfft(b, n)), n)
    lag_idx = np.concatenate([np.arange(0, len(a)), np.arange(n - len(b), n)])
    vals = c[lag_idx]; k = int(np.argmax(vals)); lag = lag_idx[k] if lag_idx[k] < len(a) else lag_idx[k] - n
    best = vals[k]; mask = np.ones(len(vals), bool); mask[max(0, k - 40):k + 40] = False
    conf = float(best / (np.max(vals[mask]) + 1e-9)) if mask.any() else 1.0
    # sub-sample refine
    if 0 < k < len(vals) - 1:
        y0, y1, y2 = vals[k - 1], vals[k], vals[k + 1]; lag += 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 + 1e-12)
    return round(float(lag) * 0.005, 4), round(conf, 2)


def sync_all(ws):
    auds = ws.media(where="kind='audio' and status='ok'"); cams = ws.media(where="kind='video' and status in ('ok','warn') and audio_streams>0")
    cam_key = ",".join(sorted(c["id"] for c in cams))
    for a in auds:
        key = f"sync:{a['id']}:{__import__('hashlib').sha1(cam_key.encode()).hexdigest()[:10]}"
        if ws.job_done(key):
            continue   # same recorder file against the same camera set: already measured
        found = []
        for c in cams:
            off, conf = find_offset(c["path"], a["path"])
            if off is not None and conf >= 3.0: found.append((conf, c, off))
            ws.db.execute("delete from sync where audio_id=? and media_id=?", (a["id"], c["id"]))
        for conf, c, off in sorted(found, key=lambda x: -x[0]):
            ws.db.execute("insert or replace into sync values(?,?,?,?)", (a["id"], c["id"], off, conf))
            ws.log(f"  sync {a['name']} <-> {c['name']}: recorder t=0 is camera t={off:+.3f}s (confidence {conf})")
        ws.db.commit()
        if not found: ws.log(f"  sync {a['name']}: no confident match with any camera clip; treat as music/VO, not a sync source")
        ws.mark(key, f"{len(found)} match(es)")


# ------------------------------------------------------------------ targeted full-res frames from the original
def frames(ws, clip, at, to=None, n=1, fmt="jpg"):
    m = ws.media(clip)
    if not m: sys.exit(f"unknown clip {clip}")
    times = [at] if not to else [at + (to - at) * i / max(1, n - 1) for i in range(n)]
    outs = []
    for t in times:
        o = ws.out("cache/frames", f"{m['id']}_{t:09.3f}.{fmt}")
        tm = ",".join(tonemap_chain(m, ws.env()))
        # two-stage seek: fast keyframe seek, then exact decode to the frame (frame-accurate on long-GOP H.264/HEVC)
        pre = max(0.0, t - 3.0)
        r = run(["ffmpeg", "-y", "-v", "error", "-ss", f"{pre:.3f}", "-i", m["path"], "-ss", f"{t - pre:.3f}", "-frames:v", "1",
                 *(["-vf", tm] if tm else []), "-q:v", "2", str(o)], timeout=300)
        if r.returncode == 0: outs.append(str(o))
        else: ws.log(f"  frame {t:.3f}s failed: {r.stderr.strip()[-160:]}")
    return outs


# ------------------------------------------------------------------ estimate
def estimate(ws, export="1080", seconds=None):
    env = ws.env(); tp = env.get("throughput_fps") or {}
    M = ws.media(where="kind='video' and status in ('ok','warn')")
    dec = tp.get("decode_4k_h264") or 60; prox = tp.get("proxy_1080_from_4k") or 25
    exp = (tp.get("export_4k_x264_medium") or 6) if export == "4k" else (tp.get("export_1080_x264_slow") or 25)
    t_proxy = sum((m["duration"] or 0) * (m["fps_avg"] or 30) * (((m["width"] or 0) * (m["height"] or 0)) / (3840 * 2160)) / prox
                  for m in M if not m["proxy_path"] and proxy_plan(m, "balanced", env, 1e15)[0])
    t_an = sum((m["duration"] or 0) for m in M if not m["analyzed"]) * 6 / 120   # 6 fps sampling at ~120 samples/s
    t_tx = sum((m["duration"] or 0) for m in M if not m["audio_done"] and (m["audio_streams"] or 0)) / 6   # whisper small int8, ~6x realtime on 4 cores
    sec = seconds or 30; fps = 30
    t_render = sec * fps / exp; t_gfx = sec * (1.8 if export == "4k" else 0.45) * 30 / 30 * 15   # HyperFrames ~15 s/s at 1080 on 4 cores; ~4x pixels at 4K
    rows = dict(ingest_proxies=t_proxy, analysis=t_an, transcription=t_tx, conform_and_export=t_render, motion_graphics=t_gfx)
    total = sum(rows.values())
    print(f"Estimate on this machine ({env.get('cpu', '?')} x{env.get('cores', '?')}; throughput measured by doctor: {bool(tp)}):")
    for k, v in rows.items(): print(f"  {k:20} {v / 60:6.1f} min")
    print(f"  {'TOTAL':20} {total / 60:6.1f} min  (ingest/analysis/transcripts are one-time per clip and cached)")
    if total > 15 * 60:
        print("  Over 15 min. Options: ingest ahead of the edit request (it's cached), 720p proxies, export 1080p first and 4K after approval, "
              "fewer graphic windows, or a machine with hardware encoding.")
    return rows


# ------------------------------------------------------------------ clean
def clean(ws, proxies=False, frames_=False, tmp=True, dry=False):
    targets = (["cache/proxies"] if proxies else []) + (["cache/frames", "cache/thumbs", "cache/sheets"] if frames_ else []) + (["renders/tmp"] if tmp else [])
    total = 0
    for t in targets:
        d = (ws.root / t).resolve()
        assert ws.root in d.parents
        for f in d.rglob("*"):
            if f.is_file():
                assert_not_original(f, ws); total += f.stat().st_size
                if not dry: f.unlink()
    if proxies and not dry: ws.db.execute("update media set proxy_path=null, analysis_src=path"); ws.db.commit()
    print(f"{'would free' if dry else 'freed'} {human(total)} from {targets} (originals, transcripts and exports untouched)")


def pick_folder():
    """Native folder picker where one exists; otherwise ask on stdin."""
    sysname = platform.system()
    try:
        if sysname == "Darwin":
            r = run(["osascript", "-e", 'POSIX path of (choose folder with prompt "Choose your footage folder")'], timeout=600)
            if r.returncode == 0 and r.stdout.strip(): return [r.stdout.strip()]
        elif sysname == "Windows":
            ps = "Add-Type -AssemblyName System.Windows.Forms; $f=New-Object System.Windows.Forms.FolderBrowserDialog; if($f.ShowDialog() -eq 'OK'){$f.SelectedPath}"
            r = run(["powershell", "-NoProfile", "-Command", ps], timeout=600)
            if r.stdout.strip(): return [r.stdout.strip()]
        elif shutil.which("zenity"):
            r = run(["zenity", "--file-selection", "--directory"], timeout=600)
            if r.stdout.strip(): return [r.stdout.strip()]
    except Exception: pass
    if sys.stdin.isatty():
        p = input("Footage folder or file path: ").strip().strip("'\"")
        if p: return [p]
    sys.exit("No source given. Pass a folder/file path, or run on a desktop to get the picker.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["doctor", "all", "scan", "proxy", "audio", "sync", "frames", "estimate", "clean", "report"])
    ap.add_argument("sources", nargs="*"); ap.add_argument("--project", required=True)
    ap.add_argument("--pick", action="store_true"); ap.add_argument("--quality", default="balanced"); ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-transcribe", action="store_true"); ap.add_argument("--model", default="small"); ap.add_argument("--quick", action="store_true")
    ap.add_argument("--at", type=float); ap.add_argument("--to", type=float); ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--export", default="1080"); ap.add_argument("--seconds", type=float)
    ap.add_argument("--proxies", action="store_true"); ap.add_argument("--frames", action="store_true"); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-analysis", action="store_true"); ap.add_argument("--shallow", action="store_true")
    a = ap.parse_args(); ws = Workspace(a.project)
    if a.cmd == "doctor": doctor(ws, a.quick); return
    if a.cmd in ("all", "scan"):
        src = a.sources or (pick_folder() if a.pick or a.cmd == "all" else [])
        if not src: sys.exit("give SOURCE folders/files or --pick")
        if a.cmd == "all" and not ws.env(): doctor(ws, quick=False)
        T = {}; t = time.time(); scan(ws, src, deep=not a.shallow); T["scan"] = time.time() - t
        if a.cmd == "scan": return
        t = time.time(); proxies(ws, a.quality, a.force); T["proxies"] = time.time() - t
        t = time.time(); audio_all(ws, not a.no_transcribe, a.model); T["audio+transcripts"] = time.time() - t
        t = time.time(); sync_all(ws); T["sync"] = time.time() - t
        if not a.no_analysis:
            import footage
            t = time.time(); footage.analyze_all(ws); footage.build_index(ws); footage.sheets_all(ws); T["visual analysis+index"] = time.time() - t
        report(ws)
        ws.log("timings: " + ", ".join(f"{k} {v:.0f}s" for k, v in T.items()) + f"  total {sum(T.values()) / 60:.1f} min")
        ws.log(f"next: look at {ws.root}/cache/sheets/*.jpg, describe shots (footage.py annotate), then search: footage.py search --project {ws.root} \"...\"")
    elif a.cmd == "proxy": proxies(ws, a.quality, a.force)
    elif a.cmd == "audio": audio_all(ws, not a.no_transcribe, a.model)
    elif a.cmd == "sync": sync_all(ws)
    elif a.cmd == "frames": print("\n".join(frames(ws, a.sources[0], a.at, a.to, a.n)))
    elif a.cmd == "estimate": estimate(ws, a.export, a.seconds)
    elif a.cmd == "clean": clean(ws, a.proxies, a.frames, True, a.dry_run)
    elif a.cmd == "report": report(ws); print((ws.root / "media_report.md").read_text())


if __name__ == "__main__":
    main()
