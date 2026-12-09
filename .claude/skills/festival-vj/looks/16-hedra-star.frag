// 16 / HEDRA STAR v2: a 4-point star of light through crystal, bent by rippled glass lenses   (energy 6→10→8)   no text needed
// Ref: client clip "hedrabionics" (vj/refs/ref11-hedrabionics.mp4): monochrome caustic star, moiré ripple arcs, dark lenses
//      rising from below, white-out floods, constant zoom pump + slow CCW spin.
// North star: HOLY LIGHT, liquid-smooth. Film-camera feel: 5-tap motion blur (180° shutter), eased hits, no hard cuts.
//             Black & white core; the tension palette lives in the light physics: spectral fringe (blood red out / electric blue in),
//             burgundy halation in the peak.
// Zones:   [star: fibrous astroid light + dispersion + halation]  [glass: refracting ribbed lenses with Fresnel rims]
//          [rays: volumetric shafts through the lens gaps]  [light: overexposure blooms, shockwave rings, glints]
// Story:   1-4 BREATHE · 5-8 BUILD (fluid quake, arms stretch, spin swings) · 9 DROP (bloom-out) · 9-12 PEAK (bloom every other kick)
//          13-16 ECLIPSE (glass swallows the star) → seam
// Palette: black · white-hot #FFF0F5 · blood red #E0102F · electric blue #1E3CFF · hot pink #FF2E88 · burgundy #4A0418

const vec3 WHITE = vec3(1.0, 0.95, 0.97);
const vec3 RED   = vec3(0.88, 0.06, 0.18);
const vec3 BLUE  = vec3(0.12, 0.24, 1.0);
const vec3 PINK  = vec3(1.0, 0.18, 0.53);
const vec3 BURG  = vec3(0.29, 0.016, 0.094);

#ifndef TAPS
#define TAPS 5
#endif
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
// smooth kick: 0 at the kick, eased attack over ~1/40 beat, exponential release (no stepping)
float kick(float bp, float rel) { return (1.0 - exp(-bp * 40.0)) * exp(-bp * rel); }

// ---- the star: fibrous concave astroid. ph = loop phase of this time tap ----
float star(vec2 p, float armLen, float ph) {
  float r = length(p), a = atan(p.y, p.x);
  // fibres: noise in (angle, log radius), periodic in angle and in time
  float fib = pnoise(vec3(a / TAU * 64.0, log(r + 0.02) * 5.0, ph * 6.0), vec3(64.0, 1e4, 6.0));
  fib = 0.6 * fib + 0.4 * pnoise(vec3(a / TAU * 160.0, log(r + 0.02) * 9.0, ph * 3.0 + 7.0), vec3(160.0, 1e4, 3.0));
  vec2 q = abs(p) / armLen;
  float d = pow(sqrt(q.x) + sqrt(q.y), 2.0);
  d *= 1.0 + 0.45 * (fib - 0.5) * smoothstep(0.05, 0.6, d);          // feathered, hairy edges
  float body = smoothstep(0.95, 0.08, d) * 2.4;
  float glow = exp(-d * 4.0) * 0.55 + exp(-r * 2.5) * 0.03;             // halation
  float streaks = 0.82 + 0.36 * fib;                                   // radial light fibres inside the body
  return (body + glow) * streaks + 1.2 * exp(-r * 10.0);
}

// ---- glass lenses: returns (mask, r, R, id) of the top-most lens at q ----
vec4 lens(vec2 q, float ph, float amount) {
  vec4 best = vec4(0.0, 0.0, 1.0, 0.0);
  for (int i = 0; i < 5; i++) {
    float fi = float(i);
    float h1 = hash12(vec2(fi, 3.1)), h2 = hash12(vec2(fi, 7.7));
    float y = fract(h1 + ph * (1.0 + mod(fi, 2.0)));                    // whole cycles per loop → seamless
    float swell = sin(y * 3.14159);
    vec2 c = vec2((h2 - 0.5) * 1.7 + 0.1 * sin(TAU * ph + fi), -1.05 + 0.8 * swell);
    vec2 d = (q - c) * vec2(1.0, 1.12);
    float an = atan(d.y, d.x);
    float R = (0.42 + 0.24 * h2) * (1.0 + 0.06 * sin(an * 3.0 + TAU * ph * 2.0 + fi));   // organic, breathing outline
    float r = length(d);
    float m = smoothstep(R + 0.004, R - 0.012, r) * amount * smoothstep(0.0, 0.15, swell);
    if (m > best.x) best = vec4(m, r, R, fi);
  }
  return best;
}

struct Look { float build, peak, eclipse, dropHit, flood; };
Look energy(float b) {
  Look L;
  float bp = fract(b);
  L.build   = smoothstep(16.0, 32.0, b) * (1.0 - smoothstep(31.9, 32.0, b));
  L.peak    = smoothstep(31.9, 32.0, b) * (1.0 - smoothstep(47.5, 48.5, b));
  L.eclipse = smoothstep(48.0, 60.0, b) * (1.0 - smoothstep(61.0, 64.0, b));
  L.dropHit = smoothstep(31.98, 32.0, b) * exp(-max(b - 32.0, 0.0) * 1.8);
  float even = step(mod(floor(b), 2.0), 0.5);
  L.flood = L.dropHit * 1.4
          + L.peak * even * kick(bp, 6.0) * 0.9
          + L.build * step(3.0, mod(floor(b), 4.0)) * kick(bp, 4.5) * 0.6;
  return L;
}

vec3 scene(vec2 uv0, float b) {
  float asp = uRes.x / uRes.y;
  float ph = b / uBeats;
  float bp = fract(b);
  Look E = energy(b);

  // ---- camera: fluid quake (sum of sines at integer multiples of the beat → loop-safe, no jitter) ----
  float qa = kick(bp, 5.0) * (E.build * 1.3 + E.peak * 0.7 + E.dropHit * 1.5) + E.build * E.build * 0.45;
  vec2 shake = vec2(sin(TAU * b * 3.0) * 0.6 + sin(TAU * b * 7.0 + 1.3) * 0.4,
                    sin(TAU * b * 5.0 + 0.7) * 0.6 + sin(TAU * b * 11.0 + 2.1) * 0.4) * 0.011 * qa;
  float pump = 1.0 - 0.07 * kick(bp, 4.0) * (1.0 - E.build) + 0.035 * sin(TAU * ph * 8.0);
  vec2 q = (uv0 - 0.5 + shake) * vec2(asp, 1.0) * pump;

  float ang = TAU * ph + 0.2 * sin(TAU * ph * 4.0) + E.build * E.build * 0.5 * sin(TAU * ph * 16.0);
  vec2 ctr = 0.045 * vec2(sin(TAU * ph * 3.0), cos(TAU * ph * 2.0));
  mat2 Rm = rot(ang);
  float armLen = 0.95 + 0.2 * kick(bp, 4.0) + 0.45 * E.build * E.build + 0.3 * E.dropHit + 0.15 * E.peak;

  // ---- glass ----
  float lensAmt = clamp(0.95 - 0.25 * E.peak + 0.1 * E.build + 0.5 * E.eclipse, 0.0, 1.0);
  vec4 G = lens(q, ph, lensAmt);
  float ribs = sin(G.y * 240.0 - b * TAU * 0.5);                       // concentric Fresnel ribs
  float ribs2 = sin(G.y * 223.0 + G.w);
  vec2 qd = q;
  if (G.x > 0.0) {                                                     // refraction: bend the star through the glass
    vec2 n = normalize(q + 1e-4);
    float t = G.y / G.z;
    qd = q * (1.0 + 0.35 * t * t) + n * 0.012 * ribs;
  }

  // ---- star with spectral dispersion (3 wavelengths) ----
  vec2 p  = Rm * (q - ctr);
  vec2 pd = Rm * (qd - ctr);
  float sG = star(p, armLen, ph);
  float sR = star(p * 0.962, armLen, ph);
  float sB = star(p * 1.038, armLen, ph);
  vec3 col = WHITE * sG + RED * max(sR - sG, 0.0) * 2.0 + BLUE * max(sG - sB, 0.0) * 2.0;

  if (G.x > 0.0) {
    float sGd = star(pd, armLen, ph);
    float sRd = star(pd * 0.94, armLen, ph);
    float sBd = star(pd * 1.06, armLen, ph);
    float moire = smoothstep(0.0, 0.9, ribs * ribs2);                   // two rib frequencies beat → moiré arcs
    vec3 through = (WHITE * sGd + RED * max(sRd - sGd, 0.0) * 2.5 + BLUE * max(sGd - sBd, 0.0) * 2.5);
    through *= 0.05 + 0.4 * moire * smoothstep(0.35, 1.0, G.y / G.z); // glass is dark, light lives in the ribs near the rim
    float rim = exp(-abs(G.y - G.z) * 260.0) * (0.5 + sG) * 0.9;         // Fresnel rim catches the star
    col = mix(col, through + WHITE * rim, G.x);
  }

  // crystal core: ragged dark cluster, slowly tumbling
  vec2 cp = rot(-ang * 2.0) * p;
  float ca = atan(cp.y, cp.x);
  float cr = 0.07 + 0.02 * kick(bp, 6.0);
  float edge = cr * (1.0 + 0.35 * (pnoise(vec3(ca / TAU * 9.0, ph * 4.0, 0.0), vec3(9.0, 4.0, 1.0)) - 0.5)
                         + 0.15 * (pnoise(vec3(ca / TAU * 23.0, ph * 4.0, 5.0), vec3(23.0, 4.0, 1.0)) - 0.5));
  float gem = smoothstep(edge, edge - 0.006, length(cp)) * (1.0 - G.x);
  float facets = pnoise(vec3(ca / TAU * 7.0, length(cp) * 40.0, ph * 4.0), vec3(7.0, 1e4, 4.0));
  facets = smoothstep(0.35, 0.75, facets);
  col = mix(col, vec3(0.06 + 0.3 * facets), gem);

  // shockwave ring out of the core (eased)
  float rk = bp * (0.7 + 0.9 * E.build);
  col += mix(WHITE, BLUE, 0.35) * exp(-abs(length(q - ctr) - rk * 1.25) * 55.0) * (1.0 - bp) * (1.0 - bp) * (E.build + E.peak) * 0.6;

  // glints (4-point sparkles at the lower right, slow twinkle)
  for (int g = 0; g < 3; g++) {
    float fg = float(g);
    vec2 gp = vec2(0.38 + 0.15 * hash12(vec2(fg, 9.0)), -0.26 - 0.11 * fg) + 0.03 * vec2(sin(TAU * ph * 2.0 + fg), cos(TAU * ph * 3.0 + fg));
    vec2 d = abs(q - gp);
    float tw = 0.5 + 0.5 * sin(TAU * b * 0.5 + fg * 2.0);
    col += WHITE * (exp(-d.x * 240.0) * exp(-d.y * 28.0) + exp(-d.y * 240.0) * exp(-d.x * 28.0) + exp(-length(q - gp) * 110.0)) * 0.55 * tw;
  }

  // ---- overexposure bloom: the star swells until it fills the frame, then breathes back ----
  float f = E.flood;
  float ff = clamp(f, 0.0, 1.0);
  float bloomField = exp(-length(q - ctr) * (4.0 - 3.6 * ff * ff));
  vec3 bloomCol = mix(WHITE, mix(PINK, WHITE, 0.6), E.peak * step(1.0, mod(floor(b / 4.0), 2.0)));
  col *= 1.0 + f * 1.5;
  col += bloomCol * bloomField * f * 2.2 * (1.0 - gem * 0.5);

  // peak halation: shadows near the light go burgundy / blue, alternating per bar
  vec3 tint = mod(floor(b / 4.0), 2.0) < 0.5 ? BURG : BLUE * 0.22;
  col += tint * (1.0 - smoothstep(0.0, 0.5, luma(col))) * smoothstep(0.02, 0.25, sG) * (E.peak * 1.3 + E.build * 0.5);

  col *= 1.0 - 0.6 * E.eclipse;
  return col;
}

void main() {
  vec2 uv0 = gl_FragCoord.xy / uRes;
  // 5-tap motion blur over a 180° shutter (half a frame), centred on this frame's time
  float beatPerFrame = uBeats / uFrames;
  vec3 col = vec3(0.0);
  for (int k = 0; k < TAPS; k++) {
    float o = (TAPS > 1 ? float(k) / float(TAPS - 1) - 0.5 : 0.0) * 0.5 * beatPerFrame;
    col += scene(uv0, mod(uBeat + o, uBeats));
  }
  col /= float(TAPS);

  // ---- volumetric shafts: light from the core streaming out through gaps in the glass (centre tap only) ----
  float b = uBeat, ph = uPhase;
  Look E = energy(b);
  float asp = uRes.x / uRes.y;
  vec2 q = (uv0 - 0.5) * vec2(asp, 1.0);
  vec2 ctr = 0.045 * vec2(sin(TAU * ph * 3.0), cos(TAU * ph * 2.0));
  float lensAmt = clamp(0.95 - 0.25 * E.peak + 0.1 * E.build + 0.5 * E.eclipse, 0.0, 1.0);
  vec2 stp = (q - ctr) / 18.0;
  vec2 s = q; float shaft = 0.0, w = 1.0;
  float jit = hash12(gl_FragCoord.xy + mod(uFrame, uFrames));                        // dithered start → no banding
  s -= stp * jit;
  for (int k = 0; k < 18; k++) {
    s -= stp;
    float occ = lens(s, ph, lensAmt).x;
    shaft += (1.0 - occ) * exp(-length(s - ctr) * 3.0) * w;
    w *= 0.92;
  }
  col += WHITE * shaft * (0.008 + 0.03 * E.peak + 0.025 * E.build + 0.08 * E.dropHit) * (1.0 - lens(q, ph, lensAmt).x * 0.3);

  // ---- finish ----
  col = aces(col * 1.1);
  col *= mix(0.15, 1.0, vignette(uv0 - 0.5, 0.25, 0.95));
  col = crushBlacks(col, 0.035);
  fragColor = vec4(grain(col, 0.025), 1.0);
}
