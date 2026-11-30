"""medialib.py: shared plumbing for the media system (workspace, database, probing, safety).

Safety model: ORIGINALS ARE READ-ONLY. Every file this system writes goes through `Workspace.out()`, which refuses any
path outside the project workspace. Originals are referenced by absolute path and a content fingerprint; nothing ever
writes, renames, moves or deletes them.
"""
import hashlib, json, os, re, shutil, sqlite3, subprocess, time
from pathlib import Path

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".mxf", ".webm", ".mts", ".m2ts", ".ts", ".3gp", ".wmv", ".flv", ".mpg", ".mpeg", ".insv", ".lrv"}
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".aif", ".aiff", ".ogg", ".opus", ".caf", ".bwf"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".heic", ".tif", ".tiff", ".webp"}
# true camera RAW: sensor data that must be debayered. Not the same thing as "4K" or "high bitrate".
RAW_EXT = {".braw": "Blackmagic RAW", ".r3d": "REDCODE RAW", ".ari": "ARRIRAW", ".arx": "ARRIRAW (HDE)", ".crm": "Canon Cinema RAW Light",
           ".nev": "Nikon N-RAW", ".dng": "CinemaDNG / DNG frame", ".cr3": "Canon RAW still", ".arw": "Sony RAW still", ".nef": "Nikon RAW still"}
RAW_FIX = {
    "Blackmagic RAW": "FFmpeg has no BRAW decoder. Export from DaVinci Resolve (free) as ProRes 422 HQ, or as ProRes 4444 for grading headroom, keeping the timecode. Point ingest at the exports.",
    "REDCODE RAW": "FFmpeg cannot decode R3D. Export from REDCINE-X PRO or Resolve as ProRes 422 HQ in Log3G10, then grade from the log.",
    "ARRIRAW": "Use ARRI Reference Tool or Resolve to export ProRes 4444 in LogC.",
    "Canon Cinema RAW Light": "Use Canon RAW Development or Resolve to export ProRes 422 HQ in Canon Log.",
    "Nikon N-RAW": "Use Nikon NX Studio or Resolve 18.6+ to export ProRes 422 HQ.",
    "ProRes RAW": "FFmpeg here cannot debayer ProRes RAW. In Final Cut Pro (or Resolve 20+), export ProRes 422 HQ.",
}
HEAVY_CODECS = {"hevc", "prores", "dnxhd", "av1", "vp9", "cfhd", "mjpeg", "jpeg2000", "ffv1", "rawvideo", "v210"}
HDR_TRC = {"smpte2084": "HDR10 (PQ)", "arib-std-b67": "HLG"}


def run(cmd, timeout=None, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, **kw)


def fingerprint(p):
    """Fast content id for files of any size: size + first and last 1 MB. GB files hash in milliseconds."""
    p = Path(p); st = p.stat(); h = hashlib.sha1(str(st.st_size).encode())
    with open(p, "rb") as f:                 # read-only
        h.update(f.read(1 << 20))
        if st.st_size > 2 << 20:
            f.seek(-(1 << 20), os.SEEK_END); h.update(f.read(1 << 20))
    return h.hexdigest()[:16]


def sha256_full(p, chunk=8 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""): h.update(b)
    return h.hexdigest()


def fnum(x, default=None):
    try:
        if isinstance(x, str) and "/" in x:
            a, b = x.split("/"); return float(a) / float(b) if float(b) else default
        return float(x)
    except (TypeError, ValueError, ZeroDivisionError):
        return default


def probe(path, timeout=60):
    r = run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-show_chapters", "-of", "json", str(path)], timeout=timeout)
    if r.returncode != 0 or not r.stdout.strip():
        lines = [l.split("] ", 1)[-1].replace(str(path) + ": ", "").strip() for l in (r.stderr or "").strip().splitlines()]
        return None, list(dict.fromkeys(l for l in lines if l)) or ["ffprobe returned nothing"]
    return json.loads(r.stdout), None


def ffpath(p):
    """A file path safe inside an FFmpeg filter argument on every OS. Drive colons (C:) are escaped, backslashes become
    slashes; a path with characters FFmpeg's filter quoting can't carry (apostrophes, commas, brackets) is first copied
    to a plain temp location."""
    p = Path(p).resolve()
    if re.search(r"[',\[\];]", str(p)):
        import tempfile
        for base in (Path(tempfile.gettempdir()), Path.home() / ".cine" / "tmp", Path("/tmp")):
            if not re.search(r"[',\[\];]", str(base)):
                base.mkdir(parents=True, exist_ok=True)
                q = base / ("cine_" + hashlib.sha1(str(p).encode()).hexdigest()[:12] + p.suffix); shutil.copyfile(p, q); p = q; break
    return p.as_posix().replace(":", "\\:")


def hms(t):
    t = max(0.0, float(t)); return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{t % 60:06.3f}"


def human(n):
    for u in ["B", "KB", "MB", "GB", "TB"]:
        if abs(n) < 1024: return f"{n:.1f} {u}" if u != "B" else f"{n} B"
        n /= 1024
    return f"{n:.1f} PB"


SCHEMA = """
create table if not exists media(
  id text primary key, path text, name text, kind text, size integer, mtime real, container text, duration real,
  vcodec text, profile text, pix_fmt text, bit_depth integer, width integer, height integer, disp_w integer, disp_h integer,
  rotation integer, dar text, fps_nominal real, fps_avg real, vfr integer, vfr_note text, bitrate real, interlaced integer,
  hdr text, color_primaries text, color_trc text, colorspace text, color_range text, log_guess text,
  audio_streams integer, audio_json text, timecode text, camera text, creation_time text, start_time real, v_start real, a_start real,
  status text, problem text, fix text, raw_format text, proxy_path text, proxy_res text, proxy_reason text,
  audio_path text, analysis_src text, analyzed integer default 0, audio_done integer default 0, ingested_at real, probe_json text);
create table if not exists shots(
  id integer primary key autoincrement, media_id text, idx integer, s real, e real, rep_times text, thumbs text, hero text,
  persons integer, shot_size text, motion real, subj_dx real, cam_move text, cam_dx real, cam_dy real, cam_zoom real, cam_roll real, shake real,
  luma real, contrast real, warmth real, sat real, clip_hi real, crush real, sharp real, light text, score real, phash text, dup_of integer,
  tags text, descr text, subjects text, objects text, mood text, location text, transcript text, annotated integer default 0);
create table if not exists words(media_id text, s real, e real, w text, p real);
create table if not exists segments(media_id text, s real, e real, text text);
create table if not exists audio(media_id text primary key, I real, LRA real, TP real, speech_s real, speech_ratio real, music_prob real,
  bpm real, beat_conf real, noise_floor_db real, snr_db real, silences text, events text, waveform text, speakers text, beats text);
create table if not exists sync(audio_id text, media_id text, offset real, confidence real, primary key(audio_id, media_id));
create table if not exists jobs(key text primary key, done_at real, info text);
"""


class Workspace:
    """PROJECT/
         media.db              searchable index (sqlite, FTS5)
         media_report.md       human report from the last scan
         env.json              verified tools/hardware/throughput (from `ingest.py doctor`)
         cache/proxies|thumbs|sheets|frames|audio|waveforms|analysis   regenerable: safe to clean
         transcripts/          kept (slow to regenerate)
         renders/tmp           intermediates (safe to clean)
         exports/              finals (never auto-deleted)
         logs/
    """
    CACHE = ["cache/proxies", "cache/thumbs", "cache/sheets", "cache/frames", "cache/audio", "cache/waveforms", "cache/analysis"]
    KEEP = ["transcripts", "exports", "logs", "plans"]

    def __init__(self, root):
        self.root = Path(root).expanduser().resolve()
        for d in self.CACHE + self.KEEP + ["renders/tmp"]: (self.root / d).mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(self.root / "media.db"), timeout=30); self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA); self._migrate()

    def _migrate(self):
        cols = {r[1] for r in self.db.execute("pragma table_info(shots)")}
        for c, t in [("subj_dx", "real")]:
            if c not in cols: self.db.execute(f"alter table shots add column {c} {t}")
        self.db.commit()

    def out(self, *parts):
        p = (self.root.joinpath(*parts)).resolve()
        if self.root not in p.parents and p != self.root:
            raise PermissionError(f"refusing to write outside the project workspace: {p}")
        p.parent.mkdir(parents=True, exist_ok=True); return p

    def env(self):
        f = self.root / "env.json"; return json.loads(f.read_text()) if f.exists() else {}

    def media(self, mid=None, where="1=1", args=()):
        if mid:
            r = self.db.execute("select * from media where id=? or path=? or name=?", (mid, str(mid), str(mid))).fetchone()
            return dict(r) if r else None
        return [dict(r) for r in self.db.execute(f"select * from media where {where} order by path", args)]

    def job_done(self, key): return self.db.execute("select 1 from jobs where key=?", (key,)).fetchone() is not None
    def mark(self, key, info=""):
        self.db.execute("insert or replace into jobs values(?,?,?)", (key, time.time(), info)); self.db.commit()

    def log(self, msg):
        line = f"{time.strftime('%H:%M:%S')} {msg}"; print(line, flush=True)
        with open(self.out("logs", "ingest.log"), "a") as f: f.write(line + "\n")


def assert_not_original(path, ws):
    """Belt and braces: never let an output path equal a known original."""
    p = str(Path(path).resolve())
    if ws.db.execute("select 1 from media where path=?", (p,)).fetchone():
        raise PermissionError(f"refusing to overwrite an original: {p}")


def ffmpeg_progress(cmd, duration, label, timeout=None):
    """Run ffmpeg with a live % / speed readout. Returns (returncode, stderr_tail)."""
    cmd = cmd[:1] + ["-hide_banner", "-nostdin", "-progress", "pipe:1", "-stats_period", "2"] + cmd[1:]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    t0 = time.time(); last = 0
    import threading
    err = []
    th = threading.Thread(target=lambda: err.extend(p.stderr.readlines()), daemon=True); th.start()
    for line in p.stdout:
        if line.startswith("out_time_us=") and duration:
            try: t = int(line.split("=")[1]) / 1e6
            except ValueError: continue
            if time.time() - last > 5:
                last = time.time(); el = time.time() - t0; pct = min(100, 100 * t / duration)
                eta = el / max(t, 1e-3) * (duration - t)
                print(f"   {label}: {pct:5.1f}%  {t / max(el, 1e-3):.2f}x realtime  eta {eta:5.0f}s", flush=True)
        if timeout and time.time() - t0 > timeout:
            p.kill(); break
    p.wait(); th.join(1)
    return p.returncode, "".join(err[-6:])
