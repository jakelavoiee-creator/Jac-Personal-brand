#!/usr/bin/env python3
"""studio.py: Cine Studio, the local web app for the Cinematic Editor.

Upload original footage of any size from the browser (resumable 16 MB chunks streamed straight to disk), then it is
ingested automatically (metadata, proxies, transcripts, shots, best moments, searchable index) and can be edited from
the same page, by the built-in pipeline or by Claude Code (headless) when the `claude` CLI is installed.

  python3 studio.py [--project ~/CineProjects/Studio] [--port 8765] [--host 127.0.0.1] [--no-browser]

Runs on the machine that holds the footage. Nothing is uploaded to the internet: the browser and this server are on the
same computer, so there is no file-size cap except free disk space. Originals land in PROJECT/media/ and are made
read-only; every derived file goes to the project's cache/renders/exports folders.
"""
import argparse, hashlib, json, mimetypes, os, re, shutil, subprocess, sys, threading, time, traceback, urllib.parse, uuid, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(HERE))
from medialib import Workspace, human, hms

STATE = dict(ingest=dict(status="idle", log=[], started=None, finished=None, pending=False), jobs={})
LOCK = threading.Lock()


def log_to(buf, line, cap=400):
    buf.append(f"{time.strftime('%H:%M:%S')} {line.rstrip()}")
    del buf[:-cap]


# ------------------------------------------------------------------ background workers
def run_streamed(cmd, buf, cwd=None, env=None):
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", cwd=cwd, env=env, bufsize=1)
    for line in p.stdout:
        if any(x in line for x in ("W0000", "INFO:", "WARNING: Logging", "Sparsity", "LiteRT", "XNNPACK", "Feedback manager", "landmark_projection", "inference_runner")): continue
        with LOCK: log_to(buf, line)
    return p.wait()


def ingest_worker(root):
    """One ingest at a time; uploads that finish while it runs trigger exactly one more pass (ingest is incremental)."""
    while True:
        time.sleep(1.0)
        with LOCK:
            st = STATE["ingest"]
            if not st["pending"] or st["status"] == "running": continue
            if time.time() - st.get("last_upload", 0) < 2.0: continue   # let a batch finish landing
            st.update(pending=False, status="running", started=time.time(), finished=None)
        env = dict(os.environ, GLOG_minloglevel="2", TF_CPP_MIN_LOG_LEVEL="3", PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        rc = run_streamed([sys.executable, str(HERE / "ingest.py"), "all", str(root / "media"), "--project", str(root)], STATE["ingest"]["log"], env=env)
        with LOCK:
            STATE["ingest"].update(status="done" if rc == 0 else f"error (exit {rc})", finished=time.time())


def edit_job(root, jid, req):
    job = STATE["jobs"][jid]; buf = job["log"]
    env = dict(os.environ, GLOG_minloglevel="2", TF_CPP_MIN_LOG_LEVEL="3", PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    try:
        (root / "plans").mkdir(exist_ok=True)
        (root / "plans" / f"request_{jid}.json").write_text(json.dumps(req, indent=1))
        if req.get("engine") == "claude" and shutil.which("claude"):
            prompt = (f"Use the cinematic-editor skill. The footage project is {root} (already ingested by Cine Studio; originals in {root}/media). "
                      f"Editing instruction from the creator: \"{req.get('instruction', '')}\". Emotion: {req.get('emotion')}. Platform: {req.get('platform')}. "
                      f"Mode: {req.get('mode')}{' with music ' + req['music'] if req.get('music') else ''}. Read the creator bible if one exists. "
                      f"Think before editing (brief + decision rule), plan with scripts/cine.py, review every decision, run it, check QC and the retention map, "
                      f"fix FAILs, and finish by printing the final file path and the report path.")
            job["engine"] = "claude"
            log_to(buf, "sending the instruction to Claude Code (headless)…")
            rc = run_streamed([shutil.which("claude"), "-p", prompt, "--add-dir", str(SKILL), "--allowedTools", "Bash", "Read", "Write", "Edit", "Glob", "Grep"], buf, cwd=str(root), env=env)
        else:
            job["engine"] = "built-in pipeline"
            if req.get("mode") == "montage":
                if not req.get("music"): raise RuntimeError("montage mode needs a music file (upload one, then pick it)")
                cmd = [sys.executable, str(HERE / "cine.py"), "montage", "--project", str(root), "--music", req["music"], "--emotion", req["emotion"],
                       "--platform", req["platform"], "--max", str(req.get("max", 20)), "--sfx", req.get("sfx", "on"), "--instruction", req.get("instruction", "")]
            else:
                cmd = [sys.executable, str(HERE / "cine.py"), "plan", "--project", str(root), "--emotion", req["emotion"], "--platform", req["platform"],
                       "--max", str(req.get("max", 60))] + (["--aroll", req["aroll"]] if req.get("aroll") else []) + (["--no-crop"] if req.get("no_crop") else []) + (["--keep-takes"] if req.get("keep_takes") else []) + \
                      ["--captions", req.get("captions", "keywords"), "--caption-style", req.get("caption_style", "auto"), "--sfx", req.get("sfx", "on"),
                       "--music", req.get("music") or "auto", "--instruction", req.get("instruction", "")]
            log_to(buf, "planning…"); rc = run_streamed(cmd, buf, env=env)
            if rc == 0:
                log_to(buf, "rendering from the originals, grading, mastering, QC…")
                rc = run_streamed([sys.executable, str(HERE / "cine.py"), "run", "--project", str(root)] + (["--allow-upscale"] if req.get("allow_upscale") else []), buf, env=env)
        exports = sorted((root / "exports").glob("*.mp4"), key=lambda p: p.stat().st_mtime)
        new = [p for p in exports if p.stat().st_mtime >= job["created"]]
        job.update(status="done" if rc == 0 and new else f"error (exit {rc})" if rc else "finished (no new export found)",
                   output=new[-1].name if new else None, finished=time.time())
        if new:
            rp = new[-1].with_suffix(".report.md"); job["report"] = rp.name if rp.exists() else None
            qj = Path(str(new[-1]) + ".qc.json")
            if qj.exists(): job["qc"] = [r for r in json.loads(qj.read_text()) if r["sev"] != "PASS"]
    except Exception as e:
        log_to(buf, f"ERROR: {e}"); job.update(status="error", finished=time.time())


# ------------------------------------------------------------------ helpers
def safe_name(n):
    n = Path(n).name; n = re.sub(r"[^\w.\- ()]+", "_", n).strip() or "upload"
    return n[:180]


def clip_rows(ws):
    out = []
    for m in ws.media():
        if m["path"] and not Path(m["path"]).exists(): continue   # removed from disk since indexing
        shots = [dict(r) for r in ws.db.execute("select id, s, e, hero, shot_size, cam_move, light, score, descr from shots where media_id=? order by score desc", (m["id"],))]
        stage = ("error" if m["status"] in ("corrupt", "unavailable") else "needs export" if m["status"] == "raw_unsupported" else
                 "ready" if (m["kind"] != "video" or m["analyzed"]) and (m["audio_done"] or not m["audio_streams"]) else
                 "analyzing" if m["proxy_path"] or m["proxy_reason"] else "scanned")
        tx = ws.db.execute("select text from segments where media_id=? order by s limit 3", (m["id"],)).fetchall()
        out.append(dict(id=m["id"], name=m["name"], kind=m["kind"], status=m["status"], stage=stage, size=m["size"], size_h=human(m["size"] or 0),
                        duration=m["duration"], res=f"{m['disp_w']}x{m['disp_h']}" if m["disp_w"] else None, fps=round(m["fps_avg"] or 0, 3) if m["fps_avg"] else None,
                        codec=m["vcodec"], bit_depth=m["bit_depth"], hdr=m["hdr"], vfr=m["vfr"], log=m["log_guess"], problem=m["problem"], fix=m["fix"],
                        proxy=bool(m["proxy_path"]), proxy_reason=m["proxy_reason"], path=m["path"], shots=len(shots),
                        best=[dict(id=s["id"], t=f"{hms(s['s'])[3:]}–{hms(s['e'])[3:]}", thumb=rel(ws, s["hero"]), size=s["shot_size"], score=s["score"],
                                   move=s["cam_move"], light=s["light"], descr=s["descr"]) for s in shots[:4]],
                        transcript=" ".join(r["text"] for r in tx)))
    return out


def rel(ws, p):
    if not p: return None
    try: return Path(p).resolve().relative_to(ws.root).as_posix()   # URL path, forward slashes on every OS
    except ValueError: return None


# ------------------------------------------------------------------ HTTP
class H(BaseHTTPRequestHandler):
    server_version = "CineStudio/1.0"
    def log_message(self, *a): pass

    @property
    def ws(self): return Workspace(self.server.root)

    def js(self, obj, code=200):
        b = json.dumps(obj, default=str).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0); return json.loads(self.rfile.read(n) or b"{}") if n else {}

    def send_file(self, p, ctype=None):
        p = Path(p)
        if not p.is_file(): return self.js(dict(error="not found"), 404)
        size = p.stat().st_size; ctype = ctype or mimetypes.guess_type(str(p))[0] or "application/octet-stream"
        rng = self.headers.get("Range"); start, end = 0, size - 1
        if rng and rng.startswith("bytes="):
            a, _, b = rng[6:].partition("-"); start = int(a or 0); end = int(b) if b else size - 1
            self.send_response(206); self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else: self.send_response(200)
        self.send_header("Content-Type", ctype); self.send_header("Accept-Ranges", "bytes"); self.send_header("Content-Length", str(end - start + 1)); self.end_headers()
        with open(p, "rb") as f:
            f.seek(start); left = end - start + 1
            while left > 0:
                chunk = f.read(min(1 << 20, left))
                if not chunk: break
                try: self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError): return
                left -= len(chunk)

    def under(self, sub, relpath):
        base = (self.server.root / sub).resolve(); p = (base / urllib.parse.unquote(relpath)).resolve()
        return p if (base in p.parents or p == base) else None

    # ---------- GET
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query); path = u.path
        try:
            if path in ("/", "/index.html"): return self.send_file(SKILL / "studio" / "index.html", "text/html; charset=utf-8")
            if path == "/api/state":
                ws = self.ws; du = shutil.disk_usage(ws.root); env = ws.env()
                with LOCK: ing = dict(STATE["ingest"]); ing["log"] = ing["log"][-60:]
                return self.js(dict(project=str(ws.root), media_dir=str(ws.root / "media"), free=du.free, free_h=human(du.free),
                                    machine=dict(cpu=env.get("cpu"), cores=env.get("cores"), ram_gb=env.get("ram_gb"), gpu=env.get("gpu"),
                                                 hw_encoders=env.get("hw_encoders"), checked=bool(env)),
                                    vocab="\n".join(f"{k} => {v}" for k, v in (json.loads((ws.root / "vocab.json").read_text(encoding="utf-8")).get("fix", {}) if (ws.root / "vocab.json").exists() else {}).items()),
                                    claude_cli=bool(shutil.which("claude")), ingest=ing, clips=clip_rows(ws),
                                    emotions=list(json.loads((SKILL / "presets/emotions.json").read_text())["emotions"]),
                                    exports=[dict(name=p.name, size_h=human(p.stat().st_size)) for p in sorted((ws.root / "exports").glob("*.mp4"), key=lambda p: -p.stat().st_mtime)]))
            if path == "/api/jobs":
                with LOCK: return self.js({k: dict(v, log=v["log"][-80:]) for k, v in STATE["jobs"].items()})
            if path == "/api/search":
                import footage
                ws = self.ws; r = footage.search(ws, q.get("q", [""])[0], k=12)
                for x in r["results"]: x["hero"] = rel(ws, x.get("hero"))
                return self.js(r)
            if path.startswith("/cache/") or path.startswith("/exports/"):
                sub, _, r = path[1:].partition("/"); p = self.under(sub, r)
                return self.send_file(p) if p else self.js(dict(error="forbidden"), 403)
            return self.js(dict(error="not found"), 404)
        except Exception as e:
            traceback.print_exc(); return self.js(dict(error=str(e)), 500)

    # ---------- uploads (resumable): init -> PUT chunks at offsets -> complete
    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        try:
            root = self.server.root
            if path == "/api/upload/init":
                b = self.body(); name = safe_name(b["name"]); size = int(b["size"])
                free = shutil.disk_usage(root).free
                if size * 1.05 + (2 << 30) > free:
                    return self.js(dict(error=f"not enough disk: {human(size)} file, {human(free)} free (keeps 2 GB spare). Free space or choose another project drive."), 507)
                uid = hashlib.sha1(f"{name}|{size}|{b.get('lastModified')}".encode()).hexdigest()[:16]
                part = root / "uploads" / f"{uid}.part"; part.parent.mkdir(parents=True, exist_ok=True)
                meta = root / "uploads" / f"{uid}.json"; meta.write_text(json.dumps(dict(name=name, size=size, started=time.time())))
                final = root / "media" / name
                if final.exists() and final.stat().st_size == size:
                    return self.js(dict(id=uid, offset=size, done=True, stored=str(final)))
                return self.js(dict(id=uid, offset=part.stat().st_size if part.exists() else 0, chunk=16 << 20))
            m = re.match(r"^/api/upload/([0-9a-f]{16})/complete$", path)
            if m:
                uid = m.group(1); meta = json.loads((root / "uploads" / f"{uid}.json").read_text()); part = root / "uploads" / f"{uid}.part"
                if not part.exists() or part.stat().st_size != meta["size"]:
                    return self.js(dict(error=f"incomplete: {part.stat().st_size if part.exists() else 0} of {meta['size']} bytes"), 409)
                dest = root / "media" / meta["name"]; dest.parent.mkdir(parents=True, exist_ok=True)
                k = 1
                while dest.exists():
                    dest = root / "media" / f"{Path(meta['name']).stem} ({k}){Path(meta['name']).suffix}"; k += 1
                os.replace(part, dest); os.chmod(dest, 0o444)              # originals become read-only
                (root / "uploads" / f"{uid}.json").unlink(missing_ok=True)
                with LOCK: STATE["ingest"].update(pending=True, last_upload=time.time())
                return self.js(dict(ok=True, stored=str(dest)))
            if path == "/api/edit":
                b = self.body(); jid = uuid.uuid4().hex[:8]
                with LOCK: STATE["jobs"][jid] = dict(id=jid, status="running", created=time.time(), request=b, log=[], output=None, report=None, qc=None)
                threading.Thread(target=edit_job, args=(root, jid, b), daemon=True).start()
                return self.js(dict(id=jid))
            if path == "/api/vocab":
                b = self.body(); fix = {}
                for line in (b.get("text") or "").splitlines():
                    if "=>" in line:
                        k, v = line.split("=>", 1)
                        if k.strip() and v.strip(): fix[k.strip().lower()] = v.strip()
                (root / "vocab.json").write_text(json.dumps(dict(fix=fix), indent=1), encoding="utf-8")
                return self.js(dict(ok=True, count=len(fix)))
            if path == "/api/ingest":
                with LOCK: STATE["ingest"].update(pending=True, last_upload=0)
                return self.js(dict(ok=True))
            return self.js(dict(error="not found"), 404)
        except Exception as e:
            traceback.print_exc(); return self.js(dict(error=str(e)), 500)

    def do_PUT(self):
        m = re.match(r"^/api/upload/([0-9a-f]{16})$", urllib.parse.urlparse(self.path).path)
        if not m: return self.js(dict(error="not found"), 404)
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query); off = int(q.get("offset", ["0"])[0])
        part = self.server.root / "uploads" / f"{m.group(1)}.part"
        cur = part.stat().st_size if part.exists() else 0
        n = int(self.headers.get("Content-Length") or 0)
        if off != cur:   # client and server disagree (retry after a dropped chunk): tell the client where to resume
            self.rfile.read(n); return self.js(dict(error="offset mismatch", offset=cur), 409)
        with open(part, "ab") as f:      # stream to disk; never hold a chunk in memory twice
            left = n
            while left > 0:
                b = self.rfile.read(min(1 << 20, left))
                if not b: break
                f.write(b); left -= len(b)
        return self.js(dict(offset=part.stat().st_size))

    def do_DELETE(self):
        m = re.match(r"^/api/upload/([0-9a-f]{16})$", urllib.parse.urlparse(self.path).path)
        if not m: return self.js(dict(error="not found"), 404)
        for ext in (".part", ".json"): (self.server.root / "uploads" / f"{m.group(1)}{ext}").unlink(missing_ok=True)
        return self.js(dict(ok=True, cancelled=True))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=str(Path.home() / "CineProjects" / "Studio")); ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--host", default="127.0.0.1"); ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    ws = Workspace(a.project); (ws.root / "media").mkdir(exist_ok=True); (ws.root / "uploads").mkdir(exist_ok=True)
    if not (ws.root / "vocab.json").exists() and (SKILL / "examples/aura-vocab.json").exists():
        shutil.copy(SKILL / "examples/aura-vocab.json", ws.root / "vocab.json")   # brand spellings for captions (editable on the page)
    if not ws.env():   # verify tools/hardware once per project, in the background
        threading.Thread(target=lambda: subprocess.run([sys.executable, str(HERE / "ingest.py"), "doctor", "--project", str(ws.root)], capture_output=True), daemon=True).start()
    if any((ws.root / "media").iterdir()): STATE["ingest"].update(pending=True)   # catch up on files already there
    srv = ThreadingHTTPServer((a.host, a.port), H); srv.root = ws.root; srv.daemon_threads = True
    threading.Thread(target=ingest_worker, args=(ws.root,), daemon=True).start()
    url = f"http://{'localhost' if a.host in ('127.0.0.1', '0.0.0.0') else a.host}:{a.port}/"
    print(f"Cine Studio running at {url}\n  project: {ws.root}\n  originals are stored in: {ws.root / 'media'}\n  stop with Ctrl+C", flush=True)
    if not a.no_browser:
        try: webbrowser.open(url)
        except Exception: pass
    try: srv.serve_forever()
    except KeyboardInterrupt: pass


if __name__ == "__main__":
    main()
