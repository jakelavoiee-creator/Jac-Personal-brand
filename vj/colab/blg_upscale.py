# BLG visuals: cut the combined reel into seamless loops and AI-upscale them to 3840x2160 on a CUDA GPU.
# Built for Google Colab (free T4). Frames stream through memory: no PNGs on disk.
#   upscale(src, out_dir, cuts, model='general', only=None, test=False)
import json, os, subprocess, time, math
import numpy as np
import torch, torch.nn.functional as F

W4, H4 = 3840, 2160
MODELS = {
    # compact real-world model: fast (~10+ fps on a T4), clean on smoke and glow
    'general': ('realesr-general-x4v3.pth', 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth'),
    # big model: sharpest edges, ~10x slower
    'x4plus': ('RealESRGAN_x4plus.pth', 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth'),
}

def load_model(name, weights_dir='/content/weights', dummy=False):
    if dummy:   # pipeline test without weights: plain bicubic x4
        class D(torch.nn.Module):
            scale = 4
            def forward(self, x): return F.interpolate(x, scale_factor=4, mode='bicubic', align_corners=False)
        return D()
    import spandrel
    fn, url = MODELS[name]
    os.makedirs(weights_dir, exist_ok=True); p = os.path.join(weights_dir, fn)
    if not os.path.exists(p): subprocess.run(['wget', '-q', '-O', p, url], check=True)
    m = spandrel.ModelLoader().load_from_file(p).model
    return m.eval().cuda().half()

def loop_filter(L, fps):
    if L['type'] != 'crossfade-loop': return '[0:v]setpts=PTS-STARTPTS[v]'
    X, N = L['xfade'], L['frames']; d = f'{X / fps:.6f}'
    return (f'[0:v]split=3[a][b][c];'
            f'[a]trim=start_frame={X}:end_frame={N - X},setpts=PTS-STARTPTS[mid];'
            f'[b]trim=start_frame={N - X}:end_frame={N},setpts=PTS-STARTPTS[tail];'
            f'[c]trim=start_frame=0:end_frame={X},setpts=PTS-STARTPTS[head];'
            f'[tail][head]xfade=transition=fade:duration={d}:offset=0[x];[mid][x]concat=n=2:v=1:a=0[v]')

def nvenc_ok():
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=s=256x256:d=0.1', '-c:v', 'h264_nvenc', '-f', 'null', '-'], capture_output=True)
    return r.returncode == 0

def enc_args(fps, nv):
    common = ['-pix_fmt', 'yuv420p', '-r', str(fps), '-movflags', '+faststart', '-an']
    if nv:
        return ['-c:v', 'h264_nvenc', '-preset', 'p7', '-tune', 'hq', '-rc', 'vbr', '-cq', '16', '-b:v', '0',
                '-maxrate', '100M', '-bufsize', '200M', '-profile:v', 'high', '-level', '5.2'] + common
    return ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-profile:v', 'high', '-maxrate', '100M', '-bufsize', '200M'] + common

@torch.no_grad()
def sr_frame(model, rgb, tile, dev, half):
    """rgb uint8 HxWx3 -> float tensor 1x3x(4H)x(4W) on dev"""
    x = torch.from_numpy(rgb).to(dev).permute(2, 0, 1)[None].float().div_(255)
    if half: x = x.half()
    if not tile: return model(x).float()
    _, _, h, w = x.shape; s = 4; pad = 16
    out = torch.zeros(1, 3, h * s, w * s, device=dev)
    for y0 in range(0, h, tile):
        for x0 in range(0, w, tile):
            ya, xa = max(y0 - pad, 0), max(x0 - pad, 0)
            yb, xb = min(y0 + tile + pad, h), min(x0 + tile + pad, w)
            o = model(x[:, :, ya:yb, xa:xb]).float()
            ty, tx = min(tile, h - y0), min(tile, w - x0)
            out[:, :, y0 * s:(y0 + ty) * s, x0 * s:(x0 + tx) * s] = o[:, :, (y0 - ya) * s:(y0 - ya + ty) * s, (x0 - xa) * s:(x0 - xa + tx) * s]
    return out

def upscale(src, out_dir, cuts, model='general', only=None, test=False, dummy=False, sharpen=0.25):
    fps = cuts['fps']; sw, sh = cuts['width'], cuts['height']
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'; half = dev == 'cuda' and not dummy
    net = load_model(model, dummy=dummy)
    if not dummy: net = net.to(dev)
    tile = 540 if model == 'x4plus' else 0          # big model: 4 tiles per frame keeps memory in check
    nv = nvenc_ok(); os.makedirs(out_dir, exist_ok=True)
    print(f'device {dev} | model {model} | encoder {"NVENC" if nv else "x264"} | out {out_dir}')
    done = []
    for L in cuts['loops']:
        lid = L['name'][:2]
        if only and lid not in only: continue
        name = L['name'] + ('_ONESHOT' if L['type'] == 'one-shot' else '')
        out = os.path.join(out_dir, f'{name}_4k{fps}.mp4')
        if os.path.exists(out) and os.path.getsize(out) > 1_000_000 and not test:
            print(f'skip {name} (already done)'); done.append(out); continue
        tmp = out + '.part.mp4'
        n = L['frames'] if L['type'] != 'crossfade-loop' else L['frames'] - L['xfade']
        if test: n = min(n, 2 * fps)
        fc = loop_filter(L, fps) + (f';[v]trim=end_frame={n}[w]' if test else ';[v]null[w]')
        dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{(L["start"] - 0.3) / fps:.6f}', '-i', src, '-frames:v', str(L['frames']),
                                '-filter_complex', fc, '-map', '[w]', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        vf = f'cas={sharpen}' if sharpen else 'null'
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W4}x{H4}', '-r', str(fps), '-i', '-',
                                '-vf', vf] + enc_args(fps, nv) + [tmp], stdin=subprocess.PIPE)
        fsz = sw * sh * 3; k = 0; t0 = time.time()
        while True:
            buf = dec.stdout.read(fsz)
            if len(buf) < fsz: break
            y = sr_frame(net, np.frombuffer(buf, np.uint8).reshape(sh, sw, 3), tile, dev, half)
            # 4x (7680x4320) -> 3840x2160 with antialiasing: supersampled, keeps every reconstructed detail
            y = F.interpolate(y, size=(H4, W4), mode='bilinear', antialias=True, align_corners=False)
            enc.stdin.write(y.clamp_(0, 1).mul_(255).round_().byte()[0].permute(1, 2, 0).contiguous().cpu().numpy().tobytes())
            k += 1
            if k % 30 == 0: print(f'\r  {name}: {k}/{n} frames  {k / (time.time() - t0):.1f} fps', end='')
        dec.wait(); enc.stdin.close(); enc.wait()
        if k == 0 or enc.returncode: raise RuntimeError(f'{name}: failed ({k} frames)')
        os.replace(tmp, out); done.append(out)
        print(f'\r  {name}: {k} frames in {time.time() - t0:.0f} s  ->  {out}')
    return done
