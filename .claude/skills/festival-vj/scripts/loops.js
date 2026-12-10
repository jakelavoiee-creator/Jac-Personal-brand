#!/usr/bin/env node
// Split a combined VJ reel into frame-exact seamless loops and upscale them to 3840x2160.
//
//   node loops.js --in "BLG visuals.mp4"                          (cut list: vj/loops/blg-visuals.json)
//   node loops.js --in "BLG visuals.mp4" --upscale esrgan          (AI upscale, Real-ESRGAN on the GPU; downloads it once)
//   node loops.js --in "BLG visuals.mp4" --upscale lanczos         (fast plain upscale, no AI)
//   node loops.js --in "BLG visuals.mp4" --only 05,23 --upscale esrgan   (just some loops)
//   node loops.js --in "BLG visuals.mp4" --preview                 (small 360p check reel: every loop played twice)
//
// Options: --cuts <json>  --out <dir> (default vj/out/loops)  --model animevideo|x4plus (default animevideo)
//          --crf 14  --keep (keep the PNG frames)  --tile <px> (GPU tile size; default 128 for x4 models, 256 otherwise)
//          --test : quality check only: first 2 s of each chosen loop, written to vj/out/test/<model>/
//   models: animevideo (fast, x2)  x4plus (960x540 -> x4)  x4full (full 1080p -> 7680x4320 -> downscaled to 4K: sharpest, slowest)
// Loop types in the cut list:
//   exact-loop     : the reel already repeats; we cut exactly one cycle (frame N == frame 0) -> perfectly seamless
//   whole-loop     : plays once but its last frame already flows into its first
//   crossfade-loop : plays once; the last `xfade` frames are blended into the first ones so the wrap is invisible
//   one-shot       : a hit / transition, exported as is (not meant to loop)
const fs = require('fs'), path = require('path'), os = require('os'), https = require('https');
const { spawnSync } = require('child_process');

const args = {}; const av = process.argv.slice(2);
for (let i = 0; i < av.length; i++) if (av[i].startsWith('--')) { const k = av[i].slice(2), n = av[i + 1]; if (n === undefined || n.startsWith('--')) args[k] = true; else { args[k] = n; i++; } }
const ROOT = path.resolve(__dirname, '../../../..');
if (!args.in || !fs.existsSync(args.in)) { console.error('Give the combined video: --in "path/to/BLG visuals.mp4"'); process.exit(1); }
const cuts = JSON.parse(fs.readFileSync(args.cuts || path.join(ROOT, 'vj/loops/blg-visuals.json'), 'utf8'));
const OUT = path.resolve(args.out || path.join(ROOT, args.preview ? 'vj/out/loops-preview' : args.test ? `vj/out/test/${args.upscale === 'esrgan' ? (args.model || 'animevideo') : (args.upscale || 'lanczos')}` : 'vj/out/loops'));
fs.mkdirSync(OUT, { recursive: true });
const FPS = cuts.fps, mode = args.preview ? 'preview' : (args.upscale || 'lanczos');
const only = args.only ? String(args.only).split(',').map(s => s.trim().padStart(2, '0')) : null;
const isWin = process.platform === 'win32';

function run(cmd, a, opt = {}) {
  const r = spawnSync(cmd, a, { stdio: opt.quiet ? 'pipe' : 'inherit', maxBuffer: 1 << 30, ...opt });
  if (r.status !== 0) { console.error(`\n${cmd} failed (${r.status}). ${r.stderr ? r.stderr.toString().slice(-2000) : ''}`); process.exit(1); }
  return r;
}
const ff = (a) => run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-stats', '-y', ...a]);

// sanity: the cut list was made for a 60 fps 1920x1080 file of the same length
const probe = JSON.parse(run('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate:format=duration', '-of', 'json', args.in], { quiet: true }).stdout);
const st = probe.streams[0], [fn, fd] = st.r_frame_rate.split('/').map(Number);
if (Math.abs(fn / fd - FPS) > 0.01) { console.error(`This file is ${fn / fd} fps; the cut list expects ${FPS}. Use the original export.`); process.exit(1); }
console.log(`source  ${st.width}x${st.height} @ ${fn / fd} fps, ${(+probe.format.duration).toFixed(2)} s  ->  ${cuts.loops.length} loops, mode: ${mode}`);

// ---------- Real-ESRGAN (ncnn-vulkan: runs on Intel / AMD / NVIDIA GPUs) ----------
const TOOLS = path.join(ROOT, 'vj/tools/realesrgan');
const EXE = path.join(TOOLS, isWin ? 'realesrgan-ncnn-vulkan.exe' : 'realesrgan-ncnn-vulkan');
function download(url, dest) {
  return new Promise((res, rej) => {
    const get = (u) => https.get(u, (r) => {
      if (r.statusCode >= 300 && r.statusCode < 400 && r.headers.location) return get(r.headers.location);
      if (r.statusCode !== 200) return rej(new Error(`HTTP ${r.statusCode} for ${u}`));
      const f = fs.createWriteStream(dest); r.pipe(f); f.on('finish', () => f.close(res));
    }).on('error', rej);
    get(url);
  });
}
async function ensureEsrgan() {
  if (fs.existsSync(EXE)) return;
  fs.mkdirSync(TOOLS, { recursive: true });
  const plat = isWin ? 'windows' : process.platform === 'darwin' ? 'macos' : 'ubuntu';
  const zip = path.join(TOOLS, 'resr.zip');
  console.log('downloading Real-ESRGAN (one time, ~45 MB)...');
  await download(`https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-${plat}.zip`, zip);
  run('tar', ['-xf', zip, '-C', TOOLS]);   // tar unpacks .zip on Windows 10+, macOS and Linux
  fs.unlinkSync(zip);
  if (!isWin) fs.chmodSync(EXE, 0o755);
  if (!fs.existsSync(EXE)) { console.error(`Real-ESRGAN not found at ${EXE} after unpacking.`); process.exit(1); }
}

// ---------- per loop ----------
const scale4k = 'scale=3840:2160:force_original_aspect_ratio=increase:flags=lanczos,crop=3840:2160';
function loopFilter(L) {
  // returns [filter_complex, outLabel] that turns the raw segment [0:v] into the loop
  if (L.type !== 'crossfade-loop') return ['[0:v]setpts=PTS-STARTPTS[v]', '[v]'];
  const X = L.xfade, N = L.frames, d = (X / FPS).toFixed(6);
  // loop = frames [X, N-X) + crossfade(frames [N-X, N) -> frames [0, X)); its last frame flows into its first.
  return [`[0:v]split=3[a][b][c];` +
    `[a]trim=start_frame=${X}:end_frame=${N - X},setpts=PTS-STARTPTS[mid];` +
    `[b]trim=start_frame=${N - X}:end_frame=${N},setpts=PTS-STARTPTS[tail];` +
    `[c]trim=start_frame=0:end_frame=${X},setpts=PTS-STARTPTS[head];` +
    `[tail][head]xfade=transition=fade:duration=${d}:offset=0[x];[mid][x]concat=n=2:v=1:a=0[v]`, '[v]'];
}
function encArgs(crf, fps = FPS) {
  return ['-c:v', 'libx264', '-preset', mode === 'preview' ? 'veryfast' : 'slow', '-crf', String(crf), '-pix_fmt', 'yuv420p',
    '-profile:v', 'high', '-r', String(fps), '-movflags', '+faststart', '-an'];
}

(async () => {
  if (mode === 'esrgan') await ensureEsrgan();
  const made = [];
  for (const L of cuts.loops) {
    const id = L.name.slice(0, 2);
    if (only && !only.includes(id)) continue;
    const ss = ((L.start - 0.3) / FPS).toFixed(6);              // accurate seek lands exactly on frame `start`
    const seg = ['-ss', ss, '-i', args.in, '-frames:v', String(L.frames)];
    let [fc, lab] = loopFilter(L);
    if (args.test) { fc += `;${lab}trim=end_frame=${2 * FPS}[t]`; lab = '[t]'; }
    const name = `${L.name}${L.type === 'one-shot' ? '_ONESHOT' : ''}`;
    console.log(`\n== ${name}  (${L.type}, ${(L.frames / FPS).toFixed(3)} s)`);

    if (mode === 'preview') {
      const out = path.join(OUT, `${name}.mp4`);
      ff([...seg, '-filter_complex', `${fc};${lab}scale=640:360,fps=30,loop=1:${Math.round(L.frames * 30 / FPS)}:0,drawtext=text='${name}':x=8:y=8:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.6[o]`, '-map', '[o]', ...encArgs(30, 30), out]);
      made.push(out); continue;
    }
    const out = path.join(OUT, `${name}_4k${FPS}.mp4`);
    if (mode === 'lanczos') {
      ff([...seg, '-filter_complex', `${fc};${lab}${scale4k},cas=0.5[o]`, '-map', '[o]', ...encArgs(args.crf || 14), '-maxrate', '90M', '-bufsize', '180M', out]);
    } else if (mode === 'esrgan') {
      const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'loop-')), a = path.join(tmp, 'in'), b = path.join(tmp, 'up');
      fs.mkdirSync(a); fs.mkdirSync(b);
      const x4 = args.model === 'x4plus' || args.model === 'x4full';
      const model = x4 ? 'realesrgan-x4plus' : 'realesr-animevideov3';
      // animevideov3 x2: 1920x1080 -> 3840x2160 directly.  x4plus: feed 960x540 -> 3840x2160 (sharper smoke edges, slower).
      // x4full: no pre-shrink, upscale 1080p x4 then supersample down to 4K (keeps every source pixel).
      const pre = args.model === 'x4plus' ? ',scale=960:540:flags=area' : '';
      ff([...seg, '-filter_complex', `${fc};${lab}null${pre}[o]`, '-map', '[o]', path.join(a, '%06d.png')]);
      // Small tiles keep each GPU job short: big tiles on laptop GPUs trip the Windows GPU watchdog
      // ("vkQueueSubmit failed -4" = device lost) and Real-ESRGAN then writes black frames without failing.
      const meanSize = (d) => { const f = fs.readdirSync(d); return f.reduce((s, x) => s + fs.statSync(path.join(d, x)).size, 0) / Math.max(f.length, 1); };
      let tile = +(args.tile || (x4 ? 128 : 256)), ok = false;
      while (!ok) {
        fs.rmSync(b, { recursive: true, force: true }); fs.mkdirSync(b);
        run(EXE, ['-i', a, '-o', b, '-n', model, '-s', x4 ? '4' : '2', '-t', String(tile), '-m', path.join(TOOLS, 'models'), '-f', 'png']);
        const nIn = fs.readdirSync(a).length, nOut = fs.readdirSync(b).length;
        ok = nOut === nIn && meanSize(b) > meanSize(a);       // a real upscale is always a bigger PNG than its source
        if (!ok) {
          if (tile <= 32) { console.error('\nReal-ESRGAN keeps failing on this GPU (black/missing frames). Update the graphics driver, close other apps, or use --upscale lanczos.'); process.exit(1); }
          tile = Math.floor(tile / 2); console.log(`\n!! GPU dropped frames: retrying this loop with smaller tiles (-t ${tile})`);
        }
      }
      ff(['-framerate', String(FPS), '-i', path.join(b, '%06d.png'), '-vf', `${scale4k.replace('lanczos', args.model === 'x4full' ? 'area' : 'lanczos')},cas=0.25`, ...encArgs(args.crf || 14), '-maxrate', '90M', '-bufsize', '180M', out]);
      if (!args.keep) fs.rmSync(tmp, { recursive: true, force: true });
    } else { console.error(`unknown --upscale ${mode}`); process.exit(1); }
    made.push(out);
  }
  if (mode === 'preview' && made.length) {   // one review reel: every loop played twice back to back
    const list = path.join(OUT, 'list.txt');
    fs.writeFileSync(list, made.map(f => `file '${f.replace(/\\/g, '/').replace(/'/g, "'\\''")}'`).join('\n'));
    ff(['-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', path.join(OUT, '_ALL_LOOPS_x2_preview.mp4')]);
  }
  console.log(`\ndone: ${made.length} files in ${OUT}`);
})();
