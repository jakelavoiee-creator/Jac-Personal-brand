#!/usr/bin/env node
// festival-vj: render seamless, beat-locked GLSL loops to MP4 with deterministic frame stepping.
//
//   node vj.js render  --look 01-deep-groove --image my.jpg [--bars 16 --bpm 128 --fps 60 --res 4k|1080p]
//   node vj.js render  --look 11-blg-glitch --text BLG          (abstract + wordmark, no image needed)
//   node vj.js preview --look 01-deep-groove --image my.jpg     (live loop in your browser)
//   --start 4bar --frames 8bar   render only an excerpt (e.g. build + drop highlight)
//   --define TAPS=1,FOO=2   inject #defines into the look (e.g. TAPS=1 = no motion blur, fast previews)
//   node vj.js still   --look 01-deep-groove --image my.jpg --at 0.5   (one PNG at loop position 0..1)
//
// Time is frame / frames, never wall-clock. A slow laptop just renders slower; it never drops frames.
'use strict';
const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawn, spawnSync } = require('child_process');

const SKILL = path.resolve(__dirname, '..');
const RES = { '720p': [1280, 720], '1080p': [1920, 1080], '1440p': [2560, 1440], '4k': [3840, 2160] };

function parseArgs(argv) {
  const a = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const t = argv[i];
    if (t.startsWith('--')) {
      const k = t.slice(2), n = argv[i + 1];
      if (n === undefined || n.startsWith('--')) a[k] = true; else { a[k] = n; i++; }
    } else a._.push(t);
  }
  return a;
}

function resolveLook(look) {
  const cands = [look, path.join(SKILL, 'looks', look), path.join(SKILL, 'looks', look + '.frag')];
  const hit = cands.find(c => c && fs.existsSync(c) && fs.statSync(c).isFile());
  if (!hit) {
    const all = fs.readdirSync(path.join(SKILL, 'looks')).filter(f => f.endsWith('.frag'));
    throw new Error(`Look "${look}" not found. Available: ${all.join(', ')}`);
  }
  return hit;
}

function config(a, mode) {
  const bpm = +(a.bpm || 124), bars = +(a.bars || 16), fps = +(a.fps || 60);
  const [width, height] = a.width ? [+a.width, +a.height] : RES[String(a.res || '4k').toLowerCase()] || RES['4k'];
  const beats = bars * 4;
  // Frame count is rounded to a whole number so the loop closes exactly; the effective
  // BPM may differ from the target by a hair (e.g. 124 BPM -> 123.996), never the loop.
  const frames = Math.round((beats * 60 / bpm) * fps);
  const effBpm = beats * 60 / (frames / fps);
  if (!a.look) throw new Error('--look is required');
  // --image is optional: abstract looks render from pure math (a black 1px plate is served instead).
  if (a.image && !fs.existsSync(a.image)) throw new Error(`Image not found: ${a.image}`);
  const font = a.font ? path.resolve(a.font) : path.join(SKILL, 'assets/fonts/Unbounded.ttf');
  if ((a.text || a.phrases) && !fs.existsSync(font)) throw new Error(`Font not found: ${font}`);
  const look = resolveLook(a.look);
  return { mode, bpm, effBpm, bars, beats, fps, frames, width, height, look: path.basename(look, '.frag'), lookPath: look, particles: fs.existsSync(look.replace(/\.frag$/, '.particles.vert')), image: a.image ? path.resolve(a.image) : null,
    defines: String(a.define || '').split(',').map(x => x.trim()).filter(Boolean), text: a.text ? String(a.text) : '', sdf: /^\/\/ sdf:\s*on/m.test(fs.readFileSync(look, 'utf8')), phrases: String(a.phrases || (fs.readFileSync(look, 'utf8').match(/^\/\/ phrases:\s*(.+)$/m) || [0, ''])[1]).trim(), font, fontWeight: +(a.weight || 900), textWidth: +(a['text-width'] || 0.74) };
}

function serve(cfg) {
  const mime = { '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp' };
  const srv = http.createServer((req, res) => {
    const url = req.url.split('?')[0];
    const send = (file, type) => { res.writeHead(200, { 'Content-Type': type, 'Cache-Control': 'no-store' }); fs.createReadStream(file).pipe(res); };
    if (url === '/' || url === '/index.html') return send(path.join(SKILL, 'engine/index.html'), 'text/html');
    if (url === '/common.glsl') return send(path.join(SKILL, 'engine/common.glsl'), 'text/plain');
    if (url === '/particles') return send(cfg.lookPath.replace(/\.frag$/, '.particles.vert'), 'text/plain');
    if (url === '/look') return send(cfg.lookPath, 'text/plain'); // re-read each load: edit + refresh in preview
    if (url === '/image' && !cfg.image) { res.writeHead(200, { 'Content-Type': 'image/png' }); return res.end(Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==', 'base64')); }
    if (url === '/font') return send(cfg.font, 'font/ttf');
    if (url === '/image') return send(cfg.image, mime[path.extname(cfg.image).toLowerCase()] || 'application/octet-stream');
    if (url === '/favicon.ico') { res.writeHead(204); return res.end(); }
    if (url === '/config') { res.writeHead(200, { 'Content-Type': 'application/json' }); return res.end(JSON.stringify(cfg)); }
    res.writeHead(404); res.end();
  });
  return new Promise(r => srv.listen(cfg.port || 0, '127.0.0.1', () => r(srv)));
}

async function launch(a) {
  const { chromium } = require('playwright');
  const isWin = process.platform === 'win32';
  const gpu = a.gpu || (process.platform === 'linux' && !process.env.DISPLAY ? 'swiftshader' : 'hardware');
  const args = gpu === 'swiftshader'
    ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']
    : ['--ignore-gpu-blocklist', '--enable-gpu', '--enable-gpu-rasterization', isWin ? '--use-angle=d3d11' : process.platform === 'darwin' ? '--use-angle=metal' : '--use-angle=gl'];
  // On Windows, use Microsoft Edge (already installed, real GPU). Override with --browser chromium|chrome.
  const browser = a.browser || (isWin ? 'msedge' : 'chromium');
  const opts = { headless: !a.headed, args };
  if (browser === 'msedge' || browser === 'chrome') opts.channel = browser;
  else if (!a.headed) opts.channel = 'chromium'; // "new" headless mode keeps GPU access
  try { return await chromium.launch(opts); }
  catch (e) { delete opts.channel; return chromium.launch(opts); }
}

async function openPage(browser, cfg, base) {
  const page = await browser.newPage({ viewport: { width: Math.min(cfg.width, 1920), height: Math.min(cfg.height, 1080) } });
  page.on('console', m => { if (m.type() === 'error') console.error('[page]', m.text()); });
  await page.goto(base + '/');
  await page.waitForFunction(() => window.vjReady || window.vjError, null, { timeout: 120000 });
  const err = await page.evaluate(() => window.vjError);
  if (err) throw new Error('Shader/engine error:\n' + err);
  return page;
}

function ffmpegArgs(a, cfg, out, inCodec) {
  const codec = String(a.codec || 'h264').toLowerCase();
  const input = ['-hide_banner', '-loglevel', 'error', '-stats', '-y', '-f', 'image2pipe', '-framerate', String(cfg.fps), '-c:v', inCodec, '-i', '-'];
  const meta = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709'];
  if (codec === 'hap') return [...input, '-c:v', 'hap', '-format', 'hap_q', '-chunks', '4', out];
  if (codec === 'prores') return [...input, '-c:v', 'prores_ks', '-profile:v', '3', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv422p10le', ...meta, out];
  const gop = String(cfg.fps / 2); // keyframe every 0.5 s: instant triggering / scrubbing in VJ software
  return [...input,
    '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', // correct BT.709 matrix (default would be 601)
    '-c:v', 'libx264', '-preset', a.preset || 'slow', '-crf', String(a.crf || 16), '-tune', 'film',
    // cap the peak bitrate (default 60 Mbps) so dense particle looks still play smoothly on any media player
    ...(a.maxrate === 'off' ? [] : ['-maxrate', String(a.maxrate || '60M'), '-bufsize', String(a.bufsize || '120M')]),
    '-profile:v', 'high', '-g', gop, '-keyint_min', gop, '-sc_threshold', '0', '-bf', '2',
    ...meta, '-color_range', 'tv', '-movflags', '+faststart', '-an', out];
}

async function render(a) {
  const cfg = config(a, 'render');
  const codec = String(a.codec || 'h264').toLowerCase();
  const ext = codec === 'h264' ? '.mp4' : '.mov';
  const resTag = `${cfg.height}p`.replace('2160p', '4k');
  const textTag = cfg.text ? '_' + cfg.text.replace(/[^A-Za-z0-9]+/g, '') : '';
  const out = path.resolve(a.out || path.join('vj', 'out', `${cfg.look}${textTag}_${cfg.bars}bars_${Math.round(cfg.bpm)}bpm_${resTag}${cfg.fps}${ext}`));
  fs.mkdirSync(path.dirname(out), { recursive: true });
  const start = Math.max(0, Math.round(a.start ? (String(a.start).endsWith('bar') ? parseFloat(a.start) * cfg.frames / cfg.bars : +a.start) : 0));   // --start 4bar or a frame index (highlight cuts)
  const limit = a.frames ? Math.min(String(a.frames).endsWith('bar') ? Math.round(parseFloat(a.frames) * cfg.frames / cfg.bars) : +a.frames, cfg.frames - start) : cfg.frames - start;
  const fmt = a.format === 'jpeg' ? 'jpeg' : 'png';

  console.log(`look      ${cfg.look}${cfg.text ? `  text "${cfg.text}"` : ''}\nimage     ${cfg.image || '(none: abstract)'}\nloop      ${cfg.bars} bars @ ${cfg.bpm} BPM = ${cfg.frames} frames @ ${cfg.fps} fps (${(cfg.frames / cfg.fps).toFixed(3)} s, effective ${cfg.effBpm.toFixed(3)} BPM)\noutput    ${cfg.width}x${cfg.height} ${codec} -> ${out}`);

  const srv = await serve(cfg);
  const base = `http://127.0.0.1:${srv.address().port}`;
  const browser = await launch(a);
  let ff;
  try {
    const page = await openPage(browser, cfg, base);
    console.log(`gpu       ${await page.evaluate(() => window.vj.renderer)}`);

    const seam = await page.evaluate(() => window.vj.seamDiff());
    console.log(`seam      frame 0 vs frame ${cfg.frames}: max pixel diff ${seam} ${seam === 0 ? '(perfect loop)' : '(NOT seamless: look uses non-loop time)'}`);
    if (seam !== 0 && !a.force) throw new Error('Look is not seamless. Fix it (use cyc()/uPhase only) or pass --force.');

    ff = spawn('ffmpeg', ffmpegArgs(a, cfg, out, fmt === 'jpeg' ? 'mjpeg' : 'png'), { stdio: ['pipe', 'inherit', 'inherit'] });
    const ffDone = new Promise((res, rej) => { ff.on('error', rej); ff.on('close', c => c === 0 ? res() : rej(new Error('ffmpeg exited ' + c))); });
    const t0 = Date.now();
    let pending = page.evaluate(([i, f]) => window.vj.frame(i, f), [start, fmt]);
    for (let i = 0; i < limit; i++) {
      const b64 = await pending;
      if (i + 1 < limit) pending = page.evaluate(([j, f]) => window.vj.frame(j, f), [start + i + 1, fmt]); // overlap GPU + encode
      if (!ff.stdin.write(Buffer.from(b64, 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
      if (i % 60 === 59 || i === limit - 1) {
        const el = (Date.now() - t0) / 1000, fpsR = (i + 1) / el;
        process.stdout.write(`\rframe ${i + 1}/${limit}  ${fpsR.toFixed(1)} fps  eta ${Math.round((limit - i - 1) / fpsR)} s   `);
      }
    }
    ff.stdin.end();
    await ffDone;
    console.log(`\ndone      ${out}  (${(fs.statSync(out).size / 1e6).toFixed(1)} MB, ${((Date.now() - t0) / 1000).toFixed(0)} s)`);
  } finally {
    await browser.close();
    srv.close();
  }
}

async function still(a) {
  const cfg = config(a, 'render');
  const at = Math.max(0, Math.min(0.9999, +(a.at || 0)));
  const out = path.resolve(a.out || path.join('vj', 'out', `${cfg.look}_still_${String(at).replace('.', '_')}.png`));
  fs.mkdirSync(path.dirname(out), { recursive: true });
  const srv = await serve(cfg);
  const browser = await launch(a);
  try {
    const page = await openPage(browser, cfg, `http://127.0.0.1:${srv.address().port}`);
    const b64 = await page.evaluate(i => window.vj.frame(i, 'png'), Math.floor(at * cfg.frames));
    fs.writeFileSync(out, Buffer.from(b64, 'base64'));
    console.log(out);
  } finally { await browser.close(); srv.close(); }
}

async function preview(a) {
  const cfg = config(a, 'preview');
  cfg.port = +(a.port || 5173);
  const srv = await serve(cfg);
  const url = `http://127.0.0.1:${cfg.port}/`;
  console.log(`Preview: ${url}  (edit ${cfg.lookPath}, then refresh the browser). Ctrl+C to stop.`);
  const opener = process.platform === 'win32' ? ['cmd', ['/c', 'start', '', url]] : process.platform === 'darwin' ? ['open', [url]] : ['xdg-open', [url]];
  try { spawn(opener[0], opener[1], { stdio: 'ignore', detached: true }).unref(); } catch (_) { /* open it manually */ }
  process.on('SIGINT', () => { srv.close(); process.exit(0); });
}

function doctor() {
  const ok = (m) => console.log('  OK   ' + m), bad = (m, fix) => { console.log('  MISSING ' + m + '\n       -> ' + fix); process.exitCode = 1; };
  console.log(`node ${process.version}`);
  +process.versions.node.split('.')[0] >= 18 ? ok('Node >= 18') : bad('Node >= 18', 'winget install OpenJS.NodeJS.LTS');
  const ff = spawnSync('ffmpeg', ['-hide_banner', '-encoders'], { encoding: 'utf8' });
  if (ff.status !== 0) bad('ffmpeg on PATH', 'winget install Gyan.FFmpeg  (then open a NEW terminal)');
  else { ok('ffmpeg'); /libx264/.test(ff.stdout) ? ok('libx264 (MP4)') : bad('libx264', 'install the full ffmpeg build (Gyan.FFmpeg)'); /\bhap\b/.test(ff.stdout) ? ok('hap (optional, for Resolume)') : console.log('  --   hap encoder not in this ffmpeg (optional)'); }
  try { require.resolve('playwright'); ok('playwright'); } catch (_) { bad('playwright', 'npm install   (in the repo folder)'); }
}

(async () => {
  const a = parseArgs(process.argv.slice(2));
  const cmd = a._[0];
  try {
    if (cmd === 'render') await render(a);
    else if (cmd === 'still') await still(a);
    else if (cmd === 'preview') await preview(a);
    else if (cmd === 'doctor') doctor();
    else console.log(fs.readFileSync(__filename, 'utf8').split('\n').slice(1, 8).join('\n'));
  } catch (e) { console.error('\nERROR: ' + e.message); process.exit(1); }
})();
