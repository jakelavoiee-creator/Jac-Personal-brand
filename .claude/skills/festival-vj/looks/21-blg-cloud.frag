// phrases: BLG
// sdf: on
// 21 / BLG CLOUD: clouds materialise from an empty dusk, condense into BLG, lightning on the drop, then evaporate   (energy 4→10→3)
// North star: divine weather. Volumetric cumulus lit by a hot-pink sun behind them: silver linings, deep blue shadows,
//             god rays through the gaps. The drop is lightning inside the letters. The outro evaporates them into wisps and nothing.
// Zones:   [sky: electric-blue zenith → burgundy horizon, stars]  [sun: hot pink-white disc behind the clouds]
//          [cloud: fbm density shaped by the BLG distance field, 4-tap light march, silver lining]
//          [rays: radial march toward the sun]  [lightning: internal flashes + jagged bolts]
// Story:   1-4 MATERIALISE (wisps grow) · 5-8 CONDENSE into BLG (quake) · 9 DROP (lightning) · 9-12 STORM (flash every other kick)
//          13-16 EVAPORATE (eroded, blown right) → empty sky at the seam
// Palette: black · burgundy · blood red · hot pink · soft pink · electric blue · white-hot

const vec3 WHITE = vec3(1.0, 0.95, 0.97);
const vec3 RED   = vec3(0.88, 0.06, 0.18);
const vec3 PINK  = vec3(1.0, 0.18, 0.53);
const vec3 SOFT  = vec3(1.0, 0.62, 0.78);
const vec3 BLUE  = vec3(0.12, 0.24, 1.0);
const vec3 BURG  = vec3(0.29, 0.016, 0.094);
const float FILL = 0.84, MAXH = 0.56;
#ifndef RAYSTEPS
#define RAYSTEPS 20
#endif
const vec2 SUN = vec2(0.55, 0.32);

float kick(float bp, float rel) { return (1.0 - exp(-bp * 40.0)) * exp(-bp * rel); }
float glyph(vec2 q) { float asp = uRes.x / uRes.y; return phraseDistQ(0, q / vec2(asp, 1.0) + 0.5, FILL, MAXH); }

float gAppear, gForm, gEvap;
float density(vec2 q) {
  // wind drifts the noise right; evaporation blows it faster
  vec2 w = q + vec2(-0.08 * gEvap, 0.0);
  float n  = loopFbm(w * 2.2, vec2(8.0, 4.0), vec2(1.0, 0.0), 2.0, 5);
  float n2 = loopFbm(w * 7.0 + 3.0, vec2(16.0, 8.0), vec2(2.0, 0.0), 3.0, 3);
  float wisps = smoothstep(0.5, 0.8, n) * (0.6 + 0.4 * smoothstep(-0.5, 0.2, q.y));
  float d = glyph(q);
  float letters = smoothstep(0.05, -0.03, d + (n - 0.5) * 0.09 + (n2 - 0.5) * 0.03);   // billowy edges
  float billow = smoothstep(0.25, 0.85, loopFbm(w * 5.0 + 11.0, vec2(16.0, 8.0), vec2(1.0, 0.0), 2.0, 4));
  letters *= 0.35 + 0.65 * billow + 0.25 * n2;               // lumpy cumulus inside the letters
  float shape = mix(wisps, letters, gForm);
  float erode = gEvap * (0.4 + 0.9 * n2) + pow(gEvap, 4.0) * 1.5 + (1.0 - gAppear) * 1.0;   // fully gone at the seam
  return clamp(shape * (0.75 + 0.5 * n2) - erode, 0.0, 1.0);
}

void main() {
  vec2 uv0 = gl_FragCoord.xy / uRes;
  float asp = uRes.x / uRes.y;
  float b = uBeat, bp = fract(b);
  float build = smoothstep(16.0, 32.0, b) * step(b, 32.0);
  float peak = step(32.0, b) * step(b, 48.0);
  float dropHit = step(32.0, b) * exp(-(b - 32.0) * 1.4);
  gAppear = smoothstep(0.0, 12.0, b);
  gForm = smoothstep(14.0, 31.0, b) * (1.0 - smoothstep(52.0, 62.0, b) * 0.6);
  gEvap = smoothstep(47.0, 62.0, b);

  float qa = kick(bp, 5.0) * (build * 1.2 + dropHit * 1.6 + peak * 0.4) + build * build * 0.3;
  vec2 shake = vec2(sin(TAU * b * 3.0) * 0.6 + sin(TAU * b * 7.0 + 1.3) * 0.4,
                    sin(TAU * b * 5.0 + 0.7) * 0.6 + sin(TAU * b * 11.0 + 2.1) * 0.4) * 0.01 * qa;
  vec2 q = (uv0 - 0.5 + shake) * vec2(asp, 1.0);

  // ---- sky ----
  vec3 col = mix(BURG * 0.35 + RED * 0.03, BLUE * 0.04, smoothstep(-0.55, 0.4, q.y));
  col = mix(col, vec3(0.0, 0.0, 0.012), smoothstep(0.3, 0.55, q.y));
  float st = hash12(floor(uv0 * uRes / 3.0));
  col += WHITE * step(0.997, st) * (0.4 + 0.6 * sin(TAU * uPhase * 8.0 + st * 100.0)) * smoothstep(0.0, 0.4, q.y) * 0.6;
  float sd = length(q - SUN);
  col += mix(PINK, WHITE, smoothstep(0.08, 0.0, sd)) * (smoothstep(0.07, 0.06, sd) * 1.5 + exp(-sd * 9.0) * 0.25) * (1.0 + dropHit);

  // ---- cloud: density + light march toward the sun ----
  float dn = density(q);
  vec2 L = normalize(SUN - q);
  float sh = 0.0;
  float s1 = density(q + L * 0.018); sh = s1;
  for (int i = 2; i <= 4; i++) sh += density(q + L * 0.018 * float(i));
  float trans = exp(-sh * 2.2);                                  // how much sun reaches this point
  float edge = smoothstep(0.0, 0.25, dn) * (1.0 - smoothstep(0.25, 0.7, dn));
  float facing = clamp((dn - s1) * 6.0, 0.0, 1.0);
  float silver = edge * facing * exp(-sd * 1.6) * 3.0;          // only the edges facing the sun blaze                    // forward scatter: thin edges facing the sun blaze
  vec3 lit = mix(BLUE * 0.1 + BURG * 0.12, mix(SOFT, WHITE, 0.45) * 1.4, trans * trans);
  lit += mix(PINK, WHITE, 0.5) * silver;
  lit += PINK * 0.2 * (1.0 - trans) * smoothstep(-0.2, 0.3, -q.y);   // pink bounce from the horizon on the bellies

  // ---- lightning: inside the clouds on the drop and on every other kick in the storm ----
  float even = step(mod(floor(b), 2.0), 0.5);
  float flash = dropHit * 1.5 + peak * even * kick(bp, 7.0) * 1.2 + build * step(3.0, mod(floor(b), 4.0)) * kick(bp, 9.0) * 0.6;
  float fid = floor(b);
  vec2 fp = vec2((hash12(vec2(fid, 1.0)) - 0.5) * 1.4, (hash12(vec2(fid, 2.0)) - 0.5) * 0.3);
  float inner = exp(-length(q - fp) * 3.0) * flash;
  lit += mix(WHITE, BLUE, 0.35) * inner * 3.0 * dn;
  col = mix(col, lit, smoothstep(0.0, 0.35, dn));

  // jagged bolt from the clouds down (drop + flashes)
  float by = q.y;
  float bx = fp.x + 0.06 * (loopFbm(vec2(by * 6.0, fid), vec2(8.0, 64.0), vec2(0.0), 1.0, 4) - 0.5) * 3.0;
  float bolt = exp(-abs(q.x - bx) * 600.0) * step(by, fp.y) * smoothstep(-0.6, fp.y, by);
  col += mix(WHITE, BLUE, 0.3) * bolt * flash * 2.0;
  col += WHITE * 0.15 * flash * smoothstep(0.0, 0.3, dn);       // sky lights up

  // ---- god rays: march toward the sun, light from the gaps between clouds ----
  vec2 stp = (q - SUN) / float(RAYSTEPS);
  vec2 s = q - stp * hash12(gl_FragCoord.xy + mod(uFrame, uFrames)); float rays = 0.0, w = 1.0;
  for (int i = 0; i < RAYSTEPS; i++) {
    s -= stp;
    rays += (1.0 - smoothstep(0.0, 0.3, density(s))) * exp(-length(s - SUN) * 2.5) * w;
    w *= 0.93;
  }
  col += mix(PINK, SOFT, 0.5) * rays * 20.0 / float(RAYSTEPS) * (0.004 + 0.012 * peak + 0.03 * dropHit) * gAppear;

  col = aces(col * 1.1);
  col *= mix(0.25, 1.0, vignette(uv0 - 0.5, 0.3, 0.95));
  col = crushBlacks(col, 0.01);
  fragColor = vec4(grain(col, 0.025), 1.0);
}
