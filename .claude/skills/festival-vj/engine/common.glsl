#version 300 es
// festival-vj common prelude: prepended to every look in looks/*.frag.
// RULE: all motion must come from uPhase / uBeat via the helpers below.
// Never use wall-clock seconds. That is what makes every loop seamless.
precision highp float;

uniform vec2  uRes;       // output size in px (1920x1080 or 3840x2160)
uniform sampler2D uImage; // the starting image (mipmapped, Y-up)
uniform vec2  uImageRes;  // starting image size in px
uniform float uPhase;     // 0..1 across the whole loop (frame / frames)
uniform float uBeat;      // 0..beats across the loop (64 beats = 16 bars)
uniform float uBeats;     // total beats in the loop
uniform float uFrame;     // integer frame index
uniform float uFrames;    // total frames in the loop
uniform sampler2D uText;  // --text wordmark mask, screen-aligned (r = coverage), mipmapped for glow
uniform float uHasText;   // 1 when --text was given
uniform sampler2D uParticles; // particle pass output (additive, HDR), mipmapped: textureLod(uParticles, uv, 4.) = bloom
uniform float uHasParticles;
uniform float uCount;     // particle count (vertex stage)
uniform sampler2D uAtlas; // --phrases atlas: one band per phrase (band aspect 3.556:1), see phrase()
uniform float uAtlasN;    // number of phrases
uniform sampler2D uAtlasSDF; // signed distance of the atlas (looks with a `// sdf: on` line), see phraseSDF()
uniform float uAtlasW[16];// ink width of each phrase as a fraction of its band width

#ifdef VJ_FRAGMENT
out vec4 fragColor;
#endif

#define TAU 6.28318530718

// ---------- loop-safe time ----------
// cyc(k): an angle that makes exactly k whole turns per loop. Use whole-number k.
//   16-bar loop: cyc(1.) = 1 turn / 16 bars, cyc(4.) = 1 turn / 4 bars, cyc(16.) = 1 turn / bar
float cyc(float k) { return TAU * k * uPhase; }
float beatPh()     { return fract(uBeat); }        // 0..1 inside each beat (kick at 0)
float barPh()      { return fract(uBeat / 4.0); }  // 0..1 inside each bar
float kickEnv(float sharp) { return exp(-fract(uBeat) * sharp); } // 1 on the kick, decays
// buildup ramp 0->1 over the loop that still loops (snaps back at the seam = the "drop")
float ramp()       { return uPhase; }

// ---------- hashing / noise ----------
float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * .1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float hash13(vec3 p3) { p3 = fract(p3 * .1031); p3 += dot(p3, p3.zyx + 31.32); return fract((p3.x + p3.y) * p3.z); }

// Value noise that tiles every `per` cells (per = whole numbers) -> loopable.
float pnoise(vec3 x, vec3 per) {
  vec3 i = floor(x), f = fract(x), u = f * f * (3.0 - 2.0 * f);
  #define PN_H(o) hash13(mod(i + o, per))
  float a = PN_H(vec3(0,0,0)), b = PN_H(vec3(1,0,0)), c = PN_H(vec3(0,1,0)), d = PN_H(vec3(1,1,0));
  float e = PN_H(vec3(0,0,1)), f1 = PN_H(vec3(1,0,1)), g = PN_H(vec3(0,1,1)), h = PN_H(vec3(1,1,1));
  return mix(mix(mix(a,b,u.x), mix(c,d,u.x), u.y), mix(mix(e,f1,u.x), mix(g,h,u.x), u.y), u.z);
}

// Loopable fbm. `per` = tile size in q-units (whole numbers), `drift` = whole tiles
// travelled per loop, `zPer` = whole cells of morph per loop. Seamless by construction.
float loopFbm(vec2 q, vec2 per, vec2 drift, float zPer, int oct) {
  float s = 0.0, a = 0.5, fr = 1.0, norm = 0.0;
  vec2 off = drift * per * uPhase;
  for (int o = 0; o < 8; o++) {
    if (o >= oct) break;
    vec3 x = vec3((q + off) * fr, uPhase * zPer + float(o) * 3.17);
    s += a * pnoise(x, vec3(per * fr, zPer));
    norm += a; a *= 0.5; fr *= 2.0;
  }
  return s / norm;
}

// ---------- image helpers ----------
// "object-fit: cover" UV mapping for any image aspect onto 16:9.
vec2 coverUV(vec2 uv) {
  float ra = uRes.x / uRes.y, ia = uImageRes.x / uImageRes.y;
  vec2 s = ra > ia ? vec2(1.0, ia / ra) : vec2(ra / ia, 1.0);
  return (uv - 0.5) * s + 0.5;
}
// Sample phrase i at band-local uv b (0..1 across the band, y up). Returns coverage, 0 outside the band.
float phrase(int i, vec2 b, float lod) {
  if (b.x < 0.0 || b.x > 1.0 || b.y < 0.0 || b.y > 1.0) return 0.0;
  return textureLod(uAtlas, vec2(b.x, 1.0 - (float(i) + 1.0 - b.y) / uAtlasN), lod).r;
}
// Screen uv -> band uv for phrase i, centred, scaled to fill `fill` of the screen width (capped by height).
vec2 phraseUV(int i, vec2 uv, float fill, float maxH) {
  float bandAsp = 3.5556, asp = uRes.x / uRes.y;
  float S = min(fill / max(uAtlasW[i], 1e-3), maxH * bandAsp / (0.7 * asp));
  return vec2((uv.x - 0.5) / S + 0.5, (uv.y - 0.5) * bandAsp / (asp * S) + 0.5);
}
// Signed distance to phrase i's ink, in band-width units (negative inside). Valid anywhere (box-extended outside the band).
float phraseSDF(int i, vec2 b) {
  vec2 cb = clamp(b, vec2(0.001), vec2(0.999));
  vec2 raw = textureLod(uAtlasSDF, vec2(cb.x, 1.0 - (float(i) + 1.0 - cb.y) / uAtlasN), 0.0).rg;
  float dF = (raw.x - 0.5) * 96.0 / 1024.0;       // fine channel, px → band widths (SDF texture is 1024 px wide)
  float dC = (raw.y - 0.5) * 512.0 / 1024.0;      // coarse channel, reaches 5x further
  float d = abs(dF) < 0.044 ? dF : dC;
  vec2 o = (b - cb) * vec2(1.0, 1.0 / 3.5556);   // outside the band: add the box distance (y in band-width units)
  return d + length(o);
}
// Screen-space signed distance to phrase i laid out like phraseUV(i, uv, fill, maxH), in q units (screen height = 1).
float phraseDistQ(int i, vec2 uv, float fill, float maxH) {
  float asp = uRes.x / uRes.y;
  float S = min(fill / max(uAtlasW[i], 1e-3), maxH * 3.5556 / (0.7 * asp));
  return phraseSDF(i, phraseUV(i, uv, fill, maxH)) * S * asp;
}
// Half cap-height of phrase i in that layout (q units): letters span y in [-capHalf, +capHalf] around the centre.
float phraseCapHalfQ(int i, float fill, float maxH) {
  float asp = uRes.x / uRes.y;
  float S = min(fill / max(uAtlasW[i], 1e-3), maxH * 3.5556 / (0.7 * asp));
  return 0.35 * S * asp / 3.5556;
}
float luma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }

// ---------- finishing (LED-wall safe: deep blacks, no clipping mush) ----------
vec3 aces(vec3 x) { return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
float vignette(vec2 p, float inner, float outer) { return smoothstep(outer, inner, length(p * vec2(0.85, 1.0))); }
#ifdef VJ_FRAGMENT
// Grain that is weighted by brightness so true black stays 0 on the LED wall.
vec3 grain(vec3 col, float amt) {
  float n = hash12(gl_FragCoord.xy + mod(uFrame, uFrames) * 17.13) - 0.5;
  return col + n * amt * smoothstep(0.02, 0.25, luma(col));
}
#endif
vec3 crushBlacks(vec3 col, float floorv) { return max(col - floorv, 0.0) / (1.0 - floorv); }
