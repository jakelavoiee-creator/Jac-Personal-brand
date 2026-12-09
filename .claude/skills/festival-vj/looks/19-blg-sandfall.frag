// 19 / BLG SAND FALL: curtains of sand pour from the dark and fill the letters bottom-up; the floor opens and it drains   (energy 4→10→5)   render with --text BLG
// North star: hourglass of desire. A sheet of crimson sand rains from a slot of light in the ceiling under one spotlight; BLG builds from the bottom up like a dune. The drop detonates light out of the sculpture; the outro opens the floor.
// Zones:   [stage: black, volumetric spotlight cone, floor glow]  [ceiling slot + light shafts]  [sand: 200k grains, streaks]
//          [light: bloom, drop burst, kick pulses, floor slit in the outro]
// Story:   1-8 POUR (quake grows in 5-8) · 9 DROP (light burst out of the letters) · 9-12 SCULPTURE (grains jump on kicks) · 13-16 DRAIN → empty
// Palette: black · burgundy · blood red · hot pink · soft pink · electric blue · white-hot

const vec3 WHITE = vec3(1.0, 0.95, 0.97);
const vec3 RED   = vec3(0.88, 0.06, 0.18);
const vec3 PINK  = vec3(1.0, 0.18, 0.53);
const vec3 SOFT  = vec3(1.0, 0.62, 0.78);
const vec3 BLUE  = vec3(0.12, 0.24, 1.0);
const vec3 BURG  = vec3(0.29, 0.016, 0.094);

float kick(float bp, float rel) { return (1.0 - exp(-bp * 40.0)) * exp(-bp * rel); }
float nozzleX(float b, float n) { return 0.5 + 0.43 * sin(TAU * (b / 8.0 + n / 3.0)); }

void main() {
  vec2 uv0 = gl_FragCoord.xy / uRes;
  float asp = uRes.x / uRes.y;
  float b = uBeat, bp = fract(b);
  float build = smoothstep(16.0, 32.0, b) * step(b, 32.0);
  float peak = step(32.0, b) * step(b, 48.0);
  float drain = smoothstep(48.0, 50.0, b) * (1.0 - smoothstep(62.0, 64.0, b));
  float dropHit = step(32.0, b) * exp(-(b - 32.0) * 1.2);
  float pour = 1.0 - smoothstep(29.0, 31.5, b);

  float qa = kick(bp, 5.0) * (build * 1.2 + dropHit * 1.6 + peak * 0.4) + build * build * 0.35;
  vec2 shake = vec2(sin(TAU * b * 3.0) * 0.6 + sin(TAU * b * 7.0 + 1.3) * 0.4,
                    sin(TAU * b * 5.0 + 0.7) * 0.6 + sin(TAU * b * 11.0 + 2.1) * 0.4) * 0.008 * qa;
  vec2 uv = uv0 + shake;
  vec2 q = (uv - 0.5) * vec2(asp, 1.0);

  // ---- stage ----
  float cone = exp(-abs(q.x) * 2.2 / (0.25 + (0.6 - q.y) * 0.9)) * smoothstep(-0.6, 0.55, q.y);
  vec3 col = mix(BURG * 0.5, SOFT * 0.25, 0.3) * cone * 0.35;
  col += BURG * 0.25 * exp(-abs(q.y + 0.32) * 12.0) * exp(-abs(q.x) * 1.2);           // floor glow under the letters
  // the ceiling slot the sand pours from + soft light shafts through the falling sheet
  float capT = 0.5;
  col += mix(PINK, WHITE, 0.5) * exp(-abs(q.y - capT) * 90.0) * exp(-abs(q.x) * 0.9) * 0.6 * pour;
  float shafts = 0.5 + 0.5 * sin(q.x * 40.0 + loopFbm(vec2(q.x * 3.0, 0.0), vec2(8.0, 1.0), vec2(0.0), 2.0, 2) * 6.0);
  col += PINK * 0.05 * shafts * smoothstep(-0.25, 0.5, q.y) * exp(-abs(q.x) * 1.1) * pour;
  // ---- sand ----
  vec3 P = textureLod(uParticles, uv, 0.0).rgb;
  vec3 bloom = textureLod(uParticles, uv, 2.5).rgb * 0.4 + textureLod(uParticles, uv, 4.5).rgb * (0.4 + 2.5 * dropHit + peak * 0.8 * kick(bp, 4.0));
  col += P * 1.15 + bloom;

  // drop: light bursts out of the sculpture (radial march toward the centre through the grains)
  if (dropHit > 0.01 || peak > 0.5) {
    vec2 stp = (uv - vec2(0.5, 0.5)) / 20.0;
    vec2 s = uv; float r = 0.0, w = 1.0;
    for (int i = 0; i < 20; i++) { s -= stp; r += luma(textureLod(uParticles, s, 3.0).rgb) * w; w *= 0.93; }
    col += mix(PINK, WHITE, 0.4) * r * 0.05 * (dropHit * 3.0 + peak * kick(bp, 4.0) * 0.8);
  }
  col = mix(col, WHITE * 2.5, step(32.0, b) * smoothstep(0.2, 0.0, b - 32.0));
  // drain: a light slit opens in the floor
  col += mix(SOFT, WHITE, 0.5) * exp(-abs(q.y + 0.42) * 120.0) * exp(-abs(q.x) * 1.5) * drain * 1.2;

  col = aces(col * 1.1);
  col *= mix(0.2, 1.0, vignette(uv0 - 0.5, 0.3, 0.95));
  col = crushBlacks(col, 0.01);
  fragColor = vec4(grain(col, 0.025), 1.0);
}
