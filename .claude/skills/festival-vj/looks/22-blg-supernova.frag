// phrases: BLG
// sdf: on
// 22 / BLG SUPERNOVA: streaks of light converge into BLG, the drop detonates it into a supernova of rays   (energy 5→10→6)
// North star: pure light, the gods' typography. Thin neon filaments trace the letters, light streaks rush inward through the build,
//             the drop is a white-hot detonation: volumetric rays fired out of the letter shapes, a shockwave shaped like the word,
//             anamorphic flares, chromatic fringes. Embers drift in the afterglow.
// Zones:   [void: black + faint nebula]  [letters: filament outline → white-hot fill]  [streaks: converging light needles]
//          [rays: screen-space radial scattering from the letters]  [shock: word-shaped rings]  [flare + embers]
// Story:   1-4 FILAMENT (outline breathes on kicks) · 5-8 GATHER (needles rush in, quake) · 9 DETONATE · 9-12 PULSE (rays + shock each kick)
//          13-16 AFTERGLOW (embers rise, fade to filament) → seam
// Palette: black · burgundy · blood red · hot pink · soft pink · electric blue · white-hot

const vec3 WHITE = vec3(1.0, 0.95, 0.97);
const vec3 RED   = vec3(0.88, 0.06, 0.18);
const vec3 PINK  = vec3(1.0, 0.18, 0.53);
const vec3 SOFT  = vec3(1.0, 0.62, 0.78);
const vec3 BLUE  = vec3(0.12, 0.24, 1.0);
const vec3 BURG  = vec3(0.29, 0.016, 0.094);
const float FILL = 0.74, MAXH = 0.5;

float kick(float bp, float rel) { return (1.0 - exp(-bp * 40.0)) * exp(-bp * rel); }
float glyph(vec2 q) { float asp = uRes.x / uRes.y; return phraseDistQ(0, q / vec2(asp, 1.0) + 0.5, FILL, MAXH); }

// colour of the light by bar: pink → red → blue → white, cross-faded
vec3 hue(float b) {
  float t = b / 4.0;
  vec3 a = PINK, c = RED, e = BLUE, w = SOFT;
  float i = mod(floor(t), 4.0), f = smoothstep(0.7, 1.0, fract(t));
  vec3 c0 = i < 1.0 ? a : i < 2.0 ? c : i < 3.0 ? e : w;
  vec3 c1 = i < 1.0 ? c : i < 2.0 ? e : i < 3.0 ? w : a;
  return mix(c0, c1, f);
}

// emission of the letters at q (what the rays scatter)
float emission(vec2 q, float fillAmt) {
  float d = glyph(q);
  return smoothstep(0.003, -0.003, d) * fillAmt + exp(-abs(d) * 220.0) * 0.6;
}

void main() {
  vec2 uv0 = gl_FragCoord.xy / uRes;
  float asp = uRes.x / uRes.y;
  float b = uBeat, bp = fract(b);
  float build = smoothstep(16.0, 32.0, b) * step(b, 32.0);
  float peak = step(32.0, b) * step(b, 48.0);
  float after = smoothstep(48.0, 52.0, b);
  float dropHit = step(32.0, b) * exp(-(b - 32.0) * 0.9);
  float kk = kick(bp, 4.0);

  float qa = kick(bp, 5.0) * (build * 1.3 + dropHit * 1.8 + peak * 0.5) + build * build * 0.45;
  vec2 shake = vec2(sin(TAU * b * 3.0) * 0.6 + sin(TAU * b * 7.0 + 1.3) * 0.4,
                    sin(TAU * b * 5.0 + 0.7) * 0.6 + sin(TAU * b * 11.0 + 2.1) * 0.4) * 0.013 * qa;
  float zoom = 1.0 - 0.03 * kk * (1.0 - build) + 0.06 * dropHit;
  vec2 q = (uv0 - 0.5 + shake) * vec2(asp, 1.0) * zoom;
  vec3 H = hue(b);

  // ---- void + nebula ----
  float neb = loopFbm(q * 1.5, vec2(6.0, 4.0), vec2(1.0, 0.0), 2.0, 5);
  vec3 col = mix(BURG, BLUE * 0.4, smoothstep(0.3, 0.7, neb)) * smoothstep(0.45, 0.85, neb) * 0.12;

  // ---- letters: filament → white-hot ----
  float fillAmt = 0.05 + 0.5 * build * build + dropHit * 3.0 + peak * (0.6 + 1.2 * kk) + (1.0 - after) * 0.0;
  fillAmt *= 1.0 - 0.85 * after;
  float d = glyph(q);
  float inside = smoothstep(0.0015, -0.0015, d);
  float fil = exp(-abs(d) * 500.0) * (0.9 + 0.6 * kk) + exp(-abs(d) * 90.0) * 0.25;
  col += mix(H, WHITE, 0.4) * fil * (1.0 + build * 2.0);
  col += mix(H, WHITE, clamp(fillAmt * 0.35, 0.0, 0.8)) * inside * min(fillAmt, 1.1 + 2.0 * dropHit * dropHit);
  // interior plasma texture
  col += H * inside * smoothstep(0.4, 0.8, loopFbm(q * 8.0, vec2(16.0, 8.0), vec2(2.0, 1.0), 4.0, 4)) * (0.3 + build) * (1.0 - after * 0.7);

  // ---- build: needles of light rushing into the word ----
  float ang = atan(q.y, q.x), r = length(q);
  float bins = 220.0;
  float ai = floor((ang / TAU + 0.5) * bins);
  float af = fract((ang / TAU + 0.5) * bins) - 0.5;
  float hN = hash12(vec2(ai, 7.0));
  float speed = 1.0 + floor(hN * 3.0);                                  // whole loops of the field per beat → seamless
  float rr = fract(hN * 5.0 + b * speed * 0.5) ;
  float headR = mix(1.4, 0.15, rr);
  float needle = exp(-abs(af) * 8.0) * smoothstep(0.0, 0.02, r - headR) * exp(-(r - headR) * 6.0) * step(0.55, hash12(vec2(ai, floor(b * speed * 0.5 + hN * 5.0))));
  col += mix(H, WHITE, 0.5) * needle * (build * 1.5 + peak * 0.3) * smoothstep(0.05, 0.3, r);

  // ---- volumetric rays: march toward the word centre, accumulate emission ----
  vec2 C = vec2(0.0, 0.0);
  vec2 stp = (q - C) / 28.0;
  vec2 s = q - stp * hash12(gl_FragCoord.xy + mod(uFrame, uFrames));
  float rays = 0.0, w = 1.0;
  for (int i = 0; i < 28; i++) {
    s -= stp;
    rays += emission(s, clamp(fillAmt, 0.0, 1.5)) * w;
    w *= 0.955;
  }
  rays /= 28.0;
  float rayGain = 0.4 + 2.5 * build * build + 4.5 * dropHit + peak * (0.6 + 1.8 * kk) + (1.0 - after) * 0.0;
  rayGain *= 1.0 - 0.8 * after;
  // chromatic: hue core, blue fringe outward
  col += mix(WHITE, H, smoothstep(0.0, 0.6, r)) * rays * rayGain;
  col += BLUE * rays * rayGain * 0.3 * smoothstep(0.3, 1.0, r);

  // ---- shockwave shaped like the word (coarse SDF reaches far) ----
  float sr = (b - 32.0) * 0.06;                                                  // word-shaped near field
  col += mix(WHITE, H, 0.3) * exp(-abs(d - sr) * 70.0) * step(32.0, b) * exp(-(b - 32.0) * 3.0) * 2.0 * smoothstep(0.09, 0.05, sr);
  float cr = (b - 32.0) * 0.9;                                                  // round far field
  col += mix(WHITE, BLUE, 0.4) * exp(-abs(length(q * vec2(0.6, 1.0)) - cr) * 25.0) * step(32.0, b) * exp(-(b - 32.0) * 0.7) * 1.2;
  float kr = bp * 0.08;
  col += H * exp(-abs(d - kr) * 90.0) * (1.0 - bp) * (1.0 - bp) * (peak + build * 0.5) * 1.2;

  // ---- anamorphic flare: horizontal streak through the brightest band ----
  float fl = 0.0;
  for (int i = -6; i <= 6; i++) fl += emission(vec2(q.x + float(i) * 0.12, q.y), 1.0) * exp(-abs(float(i)) * 0.35);
  col += mix(BLUE, SOFT, 0.2) * fl * exp(-abs(q.y) * 30.0) * 0.08 * (dropHit * 4.0 + peak * kk * 1.5 + build * 0.3);

  // ---- embers: rising sparks from the letters in the afterglow (and the peak) ----
  vec2 eg = vec2(q.x * 40.0, q.y * 40.0 - uPhase * 64.0 * 1.5);
  vec2 eid = floor(eg), ef = fract(eg) - 0.5;
  float eh = hash12(eid);
  vec2 eo = vec2(hash12(eid + 3.1), hash12(eid + 5.7)) - 0.5;
  float origin = glyph(vec2(q.x, q.y - fract(eh * 7.0 + uPhase * 8.0) * 0.3));
  float ember = step(0.9, eh) * smoothstep(0.12, 0.0, length(ef - eo * 0.6)) * smoothstep(0.03, -0.02, origin);
  col += mix(H, SOFT, 0.5) * ember * (after + peak * 0.5) * (0.5 + 0.5 * sin(TAU * uPhase * 32.0 + eh * 50.0)) * 1.5;

  // drop: white-out
  col = mix(col, WHITE * 3.0, step(32.0, b) * smoothstep(0.22, 0.0, b - 32.0));

  col = aces(col * 1.05);
  col *= mix(0.2, 1.0, vignette(uv0 - 0.5, 0.3, 0.95));
  col = crushBlacks(col, 0.012);
  fragColor = vec4(grain(col, 0.025), 1.0);
}
