// 16 / HEDRA STAR: a 4-point star of light through a crystal, eclipsed by rippling dark lenses   (energy 6→10→8)   no text needed
// Ref: client clip "hedrabionics" (vj/refs/ref11-hedrabionics.mp4): monochrome caustic star, moiré ripple arcs, black lens blobs
//      rising from below, white-out floods, constant zoom pump + slow CCW spin. Flashes cluster on the beat.
// North star: holy light. Mostly black & white like the ref; the tension palette lives only at the edges: chromatic fringe
//             (blood red outside, electric blue inside) on the star arms, and a hot-pink / blue heat wash at the drop.
// Zones:   [star: astroid light, 4 long arms, crystal core silhouette]  [lenses: dark blobs with moiré ripples, rising from below]
//          [glints: small 4-point sparkles at the lens rims]  [light: white-out floods, ring shockwaves]
// Story:   1-4 BREATHE (zoom pulse per kick) · 5-8 BUILD (quake, arms stretch, spin speeds up, lens ripples strobe)
//          9 DROP (white-out flood) · 9-12 PEAK (flood on every other kick, colour wash) · 13-16 ECLIPSE (lenses swallow the star) → seam
// Palette: black · white-hot #FFF0F5 · fringe blood red #E0102F / electric blue #1E3CFF · wash hot pink #FF2E88 / burgundy #4A0418

const vec3 WHITE = vec3(1.0, 0.94, 0.96);
const vec3 RED   = vec3(0.88, 0.06, 0.18);
const vec3 BLUE  = vec3(0.12, 0.24, 1.0);
const vec3 PINK  = vec3(1.0, 0.18, 0.53);
const vec3 BURG  = vec3(0.29, 0.016, 0.094);

mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }

// 4-point astroid star: distance with exponent p<1 makes concave arms
float starField(vec2 p, float armLen, float core) {
  vec2 a = abs(p) / armLen;
  float d = pow(pow(a.x, 0.5) + pow(a.y, 0.5), 2.0);
  float body = smoothstep(0.9, 0.1, d) * 2.6;            // blown-out solid white body (ref: the star IS the light)
  return body + exp(-d * 3.0) * 0.9 + core * exp(-length(p) * 9.0);
}

// lens blobs: soft dark discs rising from below, deterministic per slot; returns (occlusion, ripple-moire)
vec2 lenses(vec2 q, float t, float amount) {
  float occ = 0.0, rip = 0.0;
  for (int i = 0; i < 6; i++) {
    float fi = float(i);
    float h1 = hash12(vec2(fi, 3.1)), h2 = hash12(vec2(fi, 7.7));
    // each blob rises on an integer number of loops → seamless
    float y = fract(h1 + uPhase * (1.0 + mod(fi, 2.0)));
    vec2 c = vec2((h2 - 0.5) * 1.6 + 0.12 * sin(cyc(1.0) + fi), -0.95 + 0.75 * sin(y * 3.14159));  // swell up from below, sink back
    float R = 0.42 + 0.25 * h2;
    float r = length((q - c) * vec2(1.0, 1.15));
    float inside = smoothstep(R, R - 0.03, r);
    occ = max(occ, inside * amount);
    // moiré ripple band just inside the rim: two close frequencies beat against each other
    float band = smoothstep(R - 0.16, R - 0.02, r) * inside;
    float m = sin(r * 230.0 - uBeat * TAU * 0.5) * sin(r * 214.0 + fi);
    rip += band * smoothstep(0.1, 0.9, m) * amount;
  }
  return vec2(occ, rip);
}

void main() {
  vec2 uv0 = gl_FragCoord.xy / uRes;
  float asp = uRes.x / uRes.y;
  float bp = beatPh();

  // ---- energy grammar ----
  float build   = smoothstep(16.0, 32.0, uBeat) * step(uBeat, 32.0);
  float peak    = step(32.0, uBeat) * step(uBeat, 48.0);
  float eclipse = smoothstep(48.0, 60.0, uBeat) * (1.0 - smoothstep(62.0, 64.0, uBeat));
  float dropHit = step(32.0, uBeat) * exp(-(uBeat - 32.0) * 1.2);
  float j = floor(uBeat * 32.0);
  float quake = exp(-bp * 5.0) * (build * 1.3 + peak * 0.7 + dropHit * 1.5) + build * build * 0.4;
  vec2 shake = vec2(hash12(vec2(j, 1.0)) - 0.5, hash12(vec2(j, 2.0)) - 0.5) * 0.02 * quake;

  // zoom pump per kick (ref: constant in/out breathing) + quake
  float pump = 1.0 - 0.06 * kickEnv(5.0) * (1.0 - build) + 0.04 * sin(cyc(8.0));
  vec2 q = ((uv0 - 0.5 + shake) * vec2(asp, 1.0)) * pump;

  // slow CCW spin (whole turns per loop) + a swing that speeds up in the build
  float ang = cyc(1.0) + 0.18 * sin(cyc(4.0)) + build * build * 0.6 * sin(cyc(16.0));
  vec2 p = rot(ang) * q;
  p += 0.04 * vec2(sin(cyc(3.0)), cos(cyc(2.0)));   // drift so the centre wanders like a hand-held lens

  // ---- star ----
  float armLen = 0.95 + 0.2 * kickEnv(4.0) + 0.4 * build * build + 0.3 * dropHit + 0.15 * peak;
  float s  = starField(p, armLen, 0.4);
  // chromatic fringe: red slightly bigger, blue slightly smaller
  float sR = starField(p * 0.965, armLen, 0.4);
  float sB = starField(p * 1.035, armLen, 0.4);
  vec3 col = WHITE * s + RED * max(sR - s, 0.0) * 2.4 + BLUE * max(s - sB, 0.0) * 2.4;
  // radial streak texture inside the arms (light scattering through the crystal)
  float an = atan(p.y, p.x);
  float streak = 0.75 + 0.25 * loopFbm(vec2(an * 6.0 / TAU * 8.0, length(p) * 3.0 - uBeat * 0.25), vec2(8.0, 16.0), vec2(0.0, 0.0), 1.0, 3);
  col *= streak;

  // crystal core: dark faceted gem silhouette in the hottest point
  vec2 cp = rot(-ang * 2.0) * p;
  float gemR = 0.07 + 0.02 * kickEnv(6.0);
  float facet = 0.0;
  for (int k = 0; k < 7; k++) {
    float fk = float(k);
    float a = fk * TAU / 7.0 + 0.3 * sin(cyc(2.0) + fk);
    facet = max(facet, dot(cp, vec2(cos(a), sin(a))));
  }
  float gem = smoothstep(gemR, gemR - 0.012, facet + 0.03 * loopFbm(cp * 30.0, vec2(8.0), vec2(1.0, 0.0), 2.0, 3) - 0.018 * loopFbm(vec2(atan(cp.y, cp.x) * 1.2, 0.0), vec2(8.0, 1.0), vec2(0.0), 1.0, 2));
  float gemShade = 0.35 + 0.35 * sin(an * 7.0 + cyc(4.0));
  col = mix(col, vec3(0.3 + 0.35 * gemShade) * vec3(0.95, 0.93, 1.0), gem);

  // ---- lenses: dark ripple blobs eclipsing the star ----
  float lensAmt = clamp(0.9 - 0.25 * peak + 0.1 * build + 0.5 * eclipse, 0.0, 1.0);
  vec2 L = lenses(q, uBeat, lensAmt);
  float strobeRip = 1.0 + build * step(0.5, fract(uBeat * 2.0)) * 1.5;     // ripples flicker in 8ths during the build
  col *= 1.0 - L.x;
  col += WHITE * L.y * 0.35 * clamp(s, 0.0, 1.5) * strobeRip;   // ripples catch the star light behind the lens

  // glints at lens rims (small 4-point sparkles, ref bottom-right)
  for (int g = 0; g < 4; g++) {
    float fg = float(g);
    vec2 gp = vec2(0.35 + 0.18 * hash12(vec2(fg, 9.0)), -0.28 - 0.12 * fg) + 0.03 * vec2(sin(cyc(2.0) + fg), cos(cyc(3.0) + fg));
    vec2 d = abs(q - gp);
    float tw = 0.5 + 0.5 * sin(cyc(16.0) + fg * 2.0);
    col += WHITE * (exp(-d.x * 260.0) * exp(-d.y * 30.0) + exp(-d.y * 260.0) * exp(-d.x * 30.0) + exp(-length(q - gp) * 120.0)) * 0.6 * tw;
  }

  // ---- light ----
  // ring shockwave out of the core on each kick in the build and peak
  float rk = bp * (0.6 + 0.9 * build);
  float ring = exp(-abs(length(q) - rk * 1.2) * 60.0) * (1.0 - bp) * (build + peak);
  col += mix(WHITE, BLUE, 0.4) * ring * 0.6;

  // white-out flood: drop + every other kick in the peak (≤ 1.1/s at 124 BPM), one on the 4th beat of each build bar
  float evenKick = step(mod(floor(uBeat), 2.0), 0.5);
  float flood = step(32.0, uBeat) * smoothstep(0.5, 0.2, uBeat - 32.0) + peak * evenKick * smoothstep(0.22, 0.05, bp)
              + build * step(3.0, mod(floor(uBeat), 4.0)) * smoothstep(0.2, 0.04, bp);   // hard white slam, hard cut back
  vec3 floodCol = mix(WHITE, mix(PINK, WHITE, 0.55), peak * step(1.0, mod(floor(uBeat / 4.0), 2.0)));
  col = mix(col, floodCol * 3.5, clamp(flood, 0.0, 1.0) * (1.0 - gem * 0.6));

  // tension heat wash in the peak: shadows to burgundy, highlights keep white (alternates pink / blue per bar)
  float lum = luma(col);
  vec3 tint = mod(floor(uBeat / 4.0), 2.0) < 0.5 ? BURG : BLUE * 0.25;
  col += tint * (1.0 - smoothstep(0.0, 0.6, lum)) * smoothstep(0.02, 0.2, s) * (peak * 1.2 + build * 0.5);

  col = mix(col, vec3(luma(col)), gem * 0.85);   // crystal stays neutral under the wash
  // eclipse: star dims as the lenses swallow it
  col *= 1.0 - 0.6 * eclipse;

  // ---- finish ----
  col = aces(col * 1.15);
  col *= mix(0.15, 1.0, vignette(uv0 - 0.5, 0.25, 0.95));
  col = crushBlacks(col, 0.015);
  fragColor = vec4(grain(col, 0.03), 1.0);
}
