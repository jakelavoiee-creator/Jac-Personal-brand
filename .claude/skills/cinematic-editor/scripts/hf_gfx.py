#!/usr/bin/env python3
"""Build a HyperFrames composition (transparent overlay) from a reel-director graphics JSON.

  python3 hf_gfx.py graphics.json --plan edit.mp4.plan.json --size 1920x1080 --duration 33.9 --out proj/
  cd proj && npx hyperframes render --format mov -o overlay.mov      # ProRes 4444 with alpha
  ffmpeg -i base.mp4 -i overlay.mov -filter_complex overlay ...       # composite (see reel-director SKILL)

Times in graphics.json are SOURCE seconds; --plan maps them onto the edited timeline.
Also writes sync.json: the exact output-time frame of every visual event (card lands, stamp contact,
word lands), computed from the same easing curves the animation uses, for sfx-mastery cue sheets.
"""
import argparse, json, math, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

# --- motion language (seconds / GSAP eases). Change here, the sync points follow automatically.
CARD_IN, CARD_EASE, CARD_BACK = 0.45, "back.out(1.8)", 1.8
CARD_OUT = 0.24
STAMP_IN = 0.18            # power4.in: accelerates INTO contact -> contact = start + STAMP_IN
PILL_IN, BADGE_IN = 0.30, 0.38
HEAD_IN, BIG_IN, BIG_STAGGER = 0.28, 0.42, 0.028
KW_OUT = 0.16


def back_out_first_unity(s, dur):
    """Time at which GSAP back.out(s) first reaches 1.0 (the 'landing' frame of a pop)."""
    c3 = s + 1
    f = lambda x: 1 + c3 * (x - 1) ** 3 + s * (x - 1) ** 2
    lo, hi = 0.0, 1.0
    for x in [i / 1000 for i in range(1, 1000)]:
        if f(x) >= 1: hi = x; break
    return hi * dur


def mapper(plan):
    segs = plan["segments"]
    def m(t):
        acc = 0.0
        for s, e in segs:
            if s <= t <= e: return acc + t - s
            if t < s: return acc
            acc += e - s
        return acc
    return m


def build(gfx_path, plan_path, W, H, dur, out):
    import cv2
    from reel import _crop_product
    gfx = json.load(open(gfx_path)); base = Path(gfx_path).parent
    m = mapper(json.load(open(plan_path)))
    out = Path(out); (out / "assets").mkdir(parents=True, exist_ok=True)
    gs = Path(__file__).resolve().parent
    # GSAP: copy from a local node_modules (CDN may be blocked)
    for cand in [gs.parent / "assets/gsap.min.js", out / "node_modules/gsap/dist/gsap.min.js", out.parent / "node_modules/gsap/dist/gsap.min.js",
                 Path.cwd() / "node_modules/gsap/dist/gsap.min.js"]:
        if cand.exists(): shutil.copy(cand, out / "assets/gsap.min.js"); break
    else:
        sys.exit("gsap.min.js not found: run `npm install gsap` next to the project")

    els, tl, sync = [], [], []
    land = back_out_first_unity(CARD_BACK, CARD_IN)
    for i, c in enumerate(gfx.get("cards", [])):
        p = Path(c["img"]); p = p if p.is_absolute() else base / p
        if c.get("crop"):  # fractional crop [x0,y0,x1,y1] of a styled product shot (keep its own background)
            im_ = cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2RGB); hh_, ww_ = im_.shape[:2]
            x0, y0, x1, y1 = c["crop"]; rgb = im_[int(y0 * hh_):int(y1 * hh_), int(x0 * ww_):int(x1 * ww_)]
            if rgb.shape[1] > 900: rgb = cv2.resize(rgb, (900, int(900 * rgb.shape[0] / rgb.shape[1])), interpolation=cv2.INTER_AREA)
        else:
            rgb = _crop_product(p, c.get("crop_bottom"))
        # embed as a JPEG data URI: the render file server 404s on some asset paths and then waits forever
        import base64
        ok_, buf = cv2.imencode(".jpg", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])
        uri = "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode()
        w = c["w"] * W; h = w * rgb.shape[0] / rgb.shape[1]
        x, y = c["x"] * W - w / 2, c["y"] * H - h / 2
        t0, t1 = m(c["in"]), m(c["out"]); rot = c.get("rot", 0)
        stamp = ""
        if c.get("stamp"):
            stamp = f'<div class="stamp" id="st{i}">{c["stamp"]}</div>'
        els.append(f'<div class="card" id="c{i}" style="left:{x:.0f}px;top:{y:.0f}px;width:{w:.0f}px;height:{h:.0f}px;'
                   f'background-image:url({uri})">{stamp}</div>')  # CSS background, not <img>: <img> stalls the render
        tl.append(f'tl.fromTo("#c{i}",{{opacity:0,scale:0.2,y:70,rotation:{rot-12}}},{{opacity:1,scale:1,y:0,rotation:{rot},duration:{CARD_IN},ease:"{CARD_EASE}"}},{t0:.3f});')
        # landed = dead still (a floating/drifting hold is a "generated" tell, HyperFrames motion.md)
        tl.append(f'tl.to("#c{i}",{{opacity:0,scale:0.7,y:-30,duration:{CARD_OUT},ease:"power2.in"}},{t1:.3f});')
        sync.append(dict(t=round(t0 + land, 3), event="card_land", id=i))
        sync.append(dict(t=round(t0 + CARD_IN * 0.18, 3), event="card_fly", id=i))
        sync.append(dict(t=round(t1, 3), event="card_exit", id=i))
        if c.get("stamp"):
            ts = m(c["stamp_at"])
            tl.append(f'tl.fromTo("#st{i}",{{opacity:0,scale:3.2,rotation:-28}},{{opacity:1,scale:1,rotation:12,duration:{STAMP_IN},ease:"power4.in"}},{ts:.3f});')
            hit = ts + STAMP_IN
            for k, (dx, dr) in enumerate([(-10, -1.5), (8, 1.2), (-5, -0.6), (0, 0)]):  # impact shake on the card
                tl.append(f'tl.to("#c{i}",{{x:{dx},rotation:{rot + dr},duration:0.035,ease:"none"}},{hit + k * 0.035:.3f});')
            sync.append(dict(t=round(hit, 3), event="stamp_contact", id=i))
    for j, b in enumerate(gfx.get("labels", []) + gfx.get("badges", [])):
        badge = j >= len(gfx.get("labels", []))
        cls = "badge" if badge else "pill"
        els.append(f'<div class="anchor" style="left:{b["x"] * W:.0f}px;top:{b["y"] * H:.0f}px"><div class="{cls}" id="p{j}">{b["text"]}</div></div>')
        t0, t1 = m(b["in"]), m(b["out"])
        dur_in = BADGE_IN if badge else PILL_IN
        tl.append(f'tl.fromTo("#p{j}",{{opacity:0,scale:0.4,y:{-40 if badge else 20}}},{{opacity:1,scale:1,y:0,duration:{dur_in},ease:"back.out(2.2)"}},{t0:.3f});')
        tl.append(f'tl.to("#p{j}",{{opacity:0,scale:0.8,duration:0.16,ease:"power2.in"}},{t1:.3f});')
        sync.append(dict(t=round(t0 + back_out_first_unity(2.2, dur_in), 3), event="badge_land" if badge else "pill_land", id=j))
    for k, kw in enumerate(gfx.get("keywords", [])):
        y = kw.get("y", 0.74) * H
        tb, to = m(kw["big_at"]), m(kw["out"])
        if kw.get("head"):
            th = m(kw["head_at"])
            els.append(f'<div class="head" id="h{k}" style="top:{y - 0.13 * H:.0f}px">{kw["head"]}</div>')
            tl.append(f'tl.fromTo("#h{k}",{{opacity:0,y:24}},{{opacity:1,y:0,duration:{HEAD_IN},ease:"power3.out"}},{th:.3f});')
            tl.append(f'tl.to("#h{k}",{{opacity:0,y:-16,duration:{KW_OUT},ease:"power2.in"}},{to:.3f});')
            sync.append(dict(t=round(th, 3), event="head_appear", id=k))
        letters = "".join(f'<span class="l">{"&nbsp;" if ch == " " else ch}</span>' for ch in kw["big"])
        size = kw.get("size", 0.13) * H
        if len(kw["big"]) > 11: size *= 11 / len(kw["big"]) * 1.15
        els.append(f'<div class="big" id="b{k}" style="top:{y - size * 0.55:.0f}px;font-size:{size:.0f}px">{letters}</div>')
        tl.append(f'tl.fromTo("#b{k} .l",{{opacity:0,y:{size * 0.7:.0f},scale:0.6}},{{opacity:1,y:0,scale:1,duration:{BIG_IN},ease:"back.out(1.6)",stagger:{BIG_STAGGER}}},{tb:.3f});')
        tl.append(f'tl.to("#b{k}",{{opacity:0,y:-24,duration:{KW_OUT},ease:"power2.in"}},{to:.3f});')
        n = len(kw["big"])
        sync.append(dict(t=round(tb + 0.10, 3), event="big_rise", id=k, text=kw["big"]))
        sync.append(dict(t=round(tb + (n - 1) * BIG_STAGGER + back_out_first_unity(1.6, BIG_IN), 3), event="big_land", id=k, text=kw["big"]))

    html = f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" />
<meta name="viewport" content="width={W}, height={H}" />
<style>
  *{{margin:0;padding:0;box-sizing:border-box;}}
  html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden;background:transparent;}}
  #root{{position:relative;width:{W}px;height:{H}px;overflow:hidden;background:transparent;font-family:Inter,Helvetica,Arial,sans-serif;}}
  .card{{position:absolute;border-radius:{0.018 * W:.0f}px;overflow:visible;opacity:0;
        box-shadow:0 {0.012 * H:.0f}px {0.04 * H:.0f}px rgba(0,0,0,.55),0 0 0 {max(2, 0.0015 * W):.0f}px rgba(255,255,255,.9);}}
  .card{{background-size:cover;background-position:center;background-color:#fff;}}
  .stamp{{position:absolute;right:-{0.012 * W:.0f}px;top:-{0.02 * H:.0f}px;background:#E8202A;color:#fff;font-weight:900;
         font-size:{0.034 * H:.0f}px;letter-spacing:.04em;padding:{0.008 * H:.0f}px {0.016 * H:.0f}px;border-radius:{0.01 * H:.0f}px;
         box-shadow:0 6px 18px rgba(0,0,0,.45);opacity:0;}}
  .anchor{{position:absolute;width:0;height:0;display:flex;align-items:center;justify-content:center;}}
  .pill,.badge{{font-weight:900;white-space:nowrap;opacity:0;border-radius:999px;}}
  .pill{{background:#fff;color:#0a0a0a;font-size:{0.03 * H:.0f}px;padding:{0.01 * H:.0f}px {0.022 * H:.0f}px;box-shadow:0 6px 20px rgba(0,0,0,.4);}}
  .badge{{background:#E8202A;color:#fff;font-size:{0.042 * H:.0f}px;padding:{0.012 * H:.0f}px {0.03 * H:.0f}px;letter-spacing:.03em;box-shadow:0 8px 26px rgba(232,32,42,.45);}}
  .head{{position:absolute;left:0;width:100%;text-align:center;color:#fff;font-weight:900;font-size:{0.048 * H:.0f}px;letter-spacing:.06em;
        text-shadow:0 3px 14px rgba(0,0,0,.65);opacity:0;}}
  .big{{position:absolute;left:0;width:100%;text-align:center;color:#fff;font-weight:900;letter-spacing:-.01em;line-height:1;
       text-shadow:0 0 28px rgba(255,255,255,.25),0 5px 22px rgba(0,0,0,.7);}}
  .big .l{{display:inline-block;opacity:0;}}
</style></head>
<body>
<div id="root" data-composition-id="root" data-start="0" data-width="{W}" data-height="{H}" data-duration="{dur:.3f}"
     data-motion-blur="on" data-motion-blur-shutter="200">
{chr(10).join(els)}
</div>
<script src="assets/gsap.min.js"></script>
<script>
  const tl = gsap.timeline({{ paused: true }});
  {chr(10).join("  " + s for s in tl)}
  tl.set({{}}, {{}}, {dur:.3f});
  window.__timelines = window.__timelines || {{}};
  window.__timelines["root"] = tl;
  tl.seek(0);
</script>
</body></html>
"""
    (out / "index.html").write_text(html)
    sync.sort(key=lambda s: s["t"])
    (out / "sync.json").write_text(json.dumps(sync, indent=1))
    print(f"wrote {out/'index.html'} with {len(els)} elements, {len(sync)} sync points")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("graphics"); ap.add_argument("--plan", required=True)
    ap.add_argument("--size", default="1920x1080"); ap.add_argument("--duration", type=float, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(); W, H = map(int, a.size.split("x"))
    build(a.graphics, a.plan, W, H, a.duration, a.out)
