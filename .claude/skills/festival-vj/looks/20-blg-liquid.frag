// phrases: BLG
// sdf: on
// 20 / BLG LIQUID: the letters are glass vessels; glowing liquid pumps in on every kick, sloshes, surges on the drop   (energy 5→10→6)
// North star: sensual and heavy. Thick glass letters fill with luminous blood-red liquid, waves slap the walls on every kick,
//             bubbles stream up, caustics dance; the drop surges it to the brim and electric blue bleeds in, marbling the red.
// Zones:   [backdrop: black + soft top light + bokeh]  [vessels: glass walls, Fresnel edge, highlight streak]
//          [liquid: depth colour, caustics, bubbles, meniscus, marbling]  [splash: droplets]  [floor: mirror reflection]
// Story:   1-8 FILL (pumped up in surges on each kick, waves grow, quake in 5-8) · 9 DROP (surge to the brim, splash, blue bleeds in)
//          9-12 MARBLE (slosh on kicks) · 13-16 DRAIN → empty at the seam
// Palette: black · burgundy · blood red · hot pink · soft pink · electric blue · white-hot

#ifndef TAPS
#define TAPS 3
#endif
const vec3 WHITE = vec3(1.0, 0.95, 0.97);
const vec3 RED   = vec3(0.88, 0.06, 0.18);
const vec3 PINK  = vec3(1.0, 0.18, 0.53);
const vec3 SOFT  = vec3(1.0, 0.62, 0.78);
const vec3 BLUE  = vec3(0.12, 0.24, 1.0);
const vec3 BURG  = vec3(0.29, 0.016, 0.094);
const float FILL = 0.8, MAXH = 0.56;
const float WALL = 0.014;

float kick(float bp, float rel) { return (1.0 - exp(-bp * 40.0)) * exp(-bp * rel); }
float glyph(vec2 q) { float asp = uRes.x / uRes.y; return phraseDistQ(0, q / vec2(asp, 1.0) + 0.5, FILL, MAXH); }

// fill level 0..1: pumped in steps (each kick pushes, then it settles) during bars 1-8; brim on the drop; drains in 13-16
float level(float b) {
  float pumped = (floor(b) + (1.0 - pow(1.0 - fract(b), 4.0))) / 32.0;   // surge on each kick
  float up = clamp(pumped, 0.0, 1.0) * 0.86;
  float brim = smoothstep(32.0, 32.4, b) * 0.12;
  float drain = smoothstep(50.0, 63.0, b);
  return mix(up + brim, 0.0, drain);
}

vec3 backdrop(vec2 q, float b) {
  vec3 c = mix(vec3(0.0), BURG * 0.12, smoothstep(-0.6, 0.6, q.y)) + WHITE * 0.05 * exp(-length(q - vec2(0.0, 0.7)) * 2.5);
  for (int i = 0; i < 8; i++) {
    float fi = float(i);
    vec2 bc = vec2(hash12(vec2(fi, 1.0)) * 3.4 - 1.7, hash12(vec2(fi, 2.0)) * 1.6 - 0.6);
    bc.x += 0.1 * sin(TAU * b / 64.0 * 3.0 + fi);
    float rr = 0.05 + 0.08 * hash12(vec2(fi, 3.0));
    c += mix(PINK, BLUE, hash12(vec2(fi, 5.0))) * smoothstep(rr, rr * 0.85, length(q - bc)) * 0.06;
  }
  return c;
}

// the vessel scene at q (used directly and for the floor reflection)
vec3 vessel(vec2 q, float b, float capH) {
  float bp = fract(b);
  float peak = step(32.0, b) * step(b, 48.0);
  float build = smoothstep(16.0, 32.0, b) * step(b, 32.0);
  vec3 col = backdrop(q, b);
  float d = glyph(q);
  float glowAmt = level(b);
  if (d > 0.01) return col + WHITE * exp(-d * 120.0) * 0.08 + PINK * exp(-d * 18.0) * 0.18 * glowAmt * (1.0 + kick(bp, 4.0));

  // surface: level + travelling waves + kick slosh (tilt that rocks left/right on alternate kicks)
  float lv = -capH + 2.0 * capH * level(b);
  float slosh = kick(bp, 2.5) * (0.4 + build + peak * 1.2 + step(32.0, b) * exp(-(b - 32.0) * 0.7) * 3.0);
  float side = mod(floor(b), 2.0) < 0.5 ? 1.0 : -1.0;
  float ys = lv + 0.012 * (1.0 + build) * sin(q.x * 9.0 - TAU * b * 0.5) + 0.006 * sin(q.x * 23.0 + TAU * b)
           + 0.035 * slosh * side * sin(q.x * 2.2 + 0.5) + 0.02 * slosh * sin(q.x * 14.0 - bp * 9.0);
  float inner = d + WALL;                                         // < 0 inside the cavity
  float liquid = smoothstep(0.002, -0.002, inner) * smoothstep(0.0015, -0.0015, q.y - ys);

  // ---- liquid ----
  float depth = clamp((ys - q.y) / (2.0 * capH), 0.0, 1.0);
  vec3 lc = mix(mix(SOFT, PINK, 0.5) * 1.6, mix(RED * 0.5, BURG * 0.6, 0.6), smoothstep(0.0, 0.8, depth));   // emissive near the surface, deep at the bottom
  // marbling: electric blue bleeds in after the drop (domain-warped noise)
  float mb = smoothstep(32.0, 34.0, b) * (1.0 - smoothstep(46.0, 52.0, b));
  vec2 wq = q * 3.0 + vec2(loopFbm(q * 2.0, vec2(4.0), vec2(0.0, 1.0), 2.0, 3), loopFbm(q * 2.0 + 7.0, vec2(4.0), vec2(1.0, 0.0), 2.0, 3)) * 2.0;
  float marble = smoothstep(0.45, 0.6, loopFbm(wq, vec2(8.0), vec2(0.0, 1.0), 3.0, 4));
  lc = mix(lc, mix(BLUE * 1.3, SOFT, 0.15 * (1.0 - depth)), marble * mb);
  // caustics: bright light filaments refracted from the surface
  float cn = loopFbm(q * vec2(6.0, 4.0), vec2(16.0, 8.0), vec2(1.0, -1.0), 4.0, 4);
  float caust = pow(1.0 - abs(sin(cn * 9.0)), 5.0) * smoothstep(0.7, 0.0, depth);
  lc += mix(SOFT, WHITE, 0.4) * caust * 0.3;
  // bubbles: rising columns (whole cell heights per loop → seamless)
  float bub = 0.0;
  for (int l = 0; l < 2; l++) {
    float fl = float(l), sc = 28.0 + fl * 16.0;
    vec2 g = vec2(q.x * sc, q.y * sc - uPhase * (24.0 + 16.0 * fl));
    vec2 id = floor(g), f = fract(g) - 0.5;
    float h = hash12(id + fl * 7.0);
    if (h > 0.72) {
      vec2 o = vec2(sin(g.y * 0.7 + h * 9.0) * 0.25, (h - 0.86) * 2.0);
      float r = 0.12 + 0.12 * fract(h * 13.0);
      float dd = length(f - o);
      bub += smoothstep(r, r - 0.06, dd) * (0.3 + 0.7 * smoothstep(r - 0.1, r, dd));   // rim-lit sphere
    }
  }
  lc += WHITE * bub * 0.6;
  // meniscus: hot line + a glow just under the surface
  float men = exp(-abs(q.y - ys) * 500.0) + 0.3 * exp(-max(ys - q.y, 0.0) * 40.0);
  lc += mix(SOFT, WHITE, 0.6) * men * 0.8;
  lc *= 1.0 + 0.5 * kick(bp, 4.0) * peak;

  col = mix(col * 0.25, lc, liquid);
  // empty glass interior: faint grey tint
  col += WHITE * 0.02 * smoothstep(0.0, -0.003, inner) * (1.0 - liquid);

  // ---- glass walls ----
  float wallM = smoothstep(0.0015, -0.0015, d) * smoothstep(-0.0015, 0.0015, inner);
  float tw = clamp(-d / WALL, 0.0, 1.0);
  float fres = pow(abs(tw * 2.0 - 1.0), 6.0);
  vec3 wc = WHITE * (0.3 + 1.4 * fres) + SOFT * 0.2;
  col = mix(col, wc + col * 0.5, wallM * (0.5 + 0.5 * fres));
  // vertical highlight streak on the glass
  col += WHITE * exp(-abs(q.x - (fract(b / 16.0) * 3.4 - 1.7)) * 25.0) * smoothstep(0.004, -0.004, d) * 0.4;
  return col;
}

vec3 render(vec2 uv0, float b) {
  float asp = uRes.x / uRes.y;
  float bp = fract(b);
  float build = smoothstep(16.0, 32.0, b) * step(b, 32.0);
  float dropHit = step(32.0, b) * exp(-(b - 32.0) * 1.4);
  float qa = kick(bp, 5.0) * (build * 1.2 + dropHit * 1.6) + build * build * 0.35;
  vec2 shake = vec2(sin(TAU * b * 3.0) * 0.6 + sin(TAU * b * 7.0 + 1.3) * 0.4,
                    sin(TAU * b * 5.0 + 0.7) * 0.6 + sin(TAU * b * 11.0 + 2.1) * 0.4) * 0.01 * qa;
  vec2 q = (uv0 - 0.5 + shake) * vec2(asp, 1.0) * (1.0 - 0.015 * kick(bp, 4.0));
  q.y -= 0.04;
  float capH = phraseCapHalfQ(0, FILL, MAXH);

  vec3 col = vessel(q, b, capH);
  // mirror floor under the letters
  float fy = -capH - 0.02;
  if (q.y < fy) {
    vec2 rq = vec2(q.x, 2.0 * fy - q.y);
    col += vessel(rq + vec2(0.004 * sin(q.y * 120.0 + b * TAU), 0.0), b, capH) * 0.28 * exp(-(fy - q.y) * 7.0);
  }

  // splash droplets: thrown from the surface on the drop and on peak kicks, ballistic arcs
  float tS = b - 32.0;
  for (int i = 0; i < 24; i++) {
    float fi = float(i);
    float hx = hash12(vec2(fi, 1.7)), hv = hash12(vec2(fi, 2.9)), hz = hash12(vec2(fi, 4.1));
    float t0 = mod(b, 2.0) + 0.0;                                         // re-thrown every 2 beats in the peak
    float t = step(32.0, b) * step(b, 48.0) * (b < 34.0 ? tS : t0);
    float strength = b < 34.0 ? 1.0 : 0.45;
    vec2 p0 = vec2((hx - 0.5) * 2.0 * FILL * asp * 0.5, capH);
    vec2 v = vec2((hz - 0.5) * 0.5, 0.5 + 0.7 * hv) * strength;
    vec2 p = p0 + v * t - vec2(0.0, 0.9) * t * t;
    float alive = step(0.001, t) * smoothstep(1.4, 0.8, t);
    float r = 0.006 + 0.008 * hz;
    col += mix(PINK, WHITE, 0.4) * smoothstep(r, r * 0.4, length((q - p) * vec2(1.0, 0.7))) * alive;
  }
  col = mix(col, WHITE * 2.5, step(32.0, b) * smoothstep(0.2, 0.0, b - 32.0));
  return col;
}

void main() {
  vec2 uv0 = gl_FragCoord.xy / uRes;
  float beatPerFrame = uBeats / uFrames;
  vec3 col = vec3(0.0);
  for (int i = 0; i < TAPS; i++) {
    float o = (TAPS > 1 ? float(i) / float(TAPS - 1) - 0.5 : 0.0) * 0.5 * beatPerFrame;
    col += render(uv0, mod(uBeat + o, uBeats));
  }
  col /= float(TAPS);
  col = aces(col * 1.05);
  col *= mix(0.2, 1.0, vignette(uv0 - 0.5, 0.3, 0.95));
  col = crushBlacks(col, 0.012);
  fragColor = vec4(grain(col, 0.025), 1.0);
}
