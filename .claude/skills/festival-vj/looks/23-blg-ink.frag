// phrases: BLG
// 23 / BLG INK: two inks, blood red and electric blue, swirl in black water and knot themselves into BLG   (energy 4→10→5)
// North star: tension in slow motion. Ink-in-water macro photography: silky tendrils, translucent edges glowing hot pink,
//             dense cores deep burgundy, a blue ink coiling around the red. The swirl tightens into the word on the build;
//             the drop blasts the ink outward in a shockwave and it snaps back; the outro lets it unravel into the current.
// Zones:   [water: black, faint backlight, suspended particles]  [red ink: warped BLG density]  [blue ink: counter-swirl]
//          [light: rim glow on thin ink, drop flash, kick pushes]
// Story:   1-4 SWIRL · 5-8 KNOT into BLG (quake) · 9 BLAST · 9-12 BREATHE (push on each kick) · 13-16 UNRAVEL → swirl at the seam
// Palette: black · burgundy · blood red · hot pink · soft pink · electric blue · white-hot

const vec3 WHITE = vec3(1.0, 0.95, 0.97);
const vec3 RED   = vec3(0.88, 0.06, 0.18);
const vec3 PINK  = vec3(1.0, 0.18, 0.53);
const vec3 SOFT  = vec3(1.0, 0.62, 0.78);
const vec3 BLUE  = vec3(0.12, 0.24, 1.0);
const vec3 BURG  = vec3(0.29, 0.016, 0.094);
const float FILL = 0.8, MAXH = 0.55;

float kick(float bp, float rel) { return (1.0 - exp(-bp * 40.0)) * exp(-bp * rel); }

// three-level domain warp (loop-safe noise), amplitude amp
vec2 warp(vec2 q, float amp, float seed) {
  vec2 p = q;
  for (int i = 0; i < 3; i++) {
    float f = 1.2 + float(i) * 1.3;
    vec2 n = vec2(loopFbm(p * f + seed, vec2(8.0, 4.0), vec2(0.0, 1.0), 2.0, 4),
                  loopFbm(p * f + seed + 5.2, vec2(8.0, 4.0), vec2(1.0, 0.0), 2.0, 4)) - 0.5;
    p += n * amp * (1.0 - float(i) * 0.25);
  }
  return p;
}

float inkAt(vec2 q, float amp, float seed, float blur) {
  float asp = uRes.x / uRes.y;
  vec2 p = warp(q, amp, seed);
  vec2 uv = p / vec2(asp, 1.0) + 0.5;
  return phrase(0, phraseUV(0, uv, FILL, MAXH), blur);
}

void main() {
  vec2 uv0 = gl_FragCoord.xy / uRes;
  float asp = uRes.x / uRes.y;
  float b = uBeat, bp = fract(b);
  float build = smoothstep(16.0, 32.0, b) * step(b, 32.0);
  float peak = step(32.0, b) * step(b, 48.0);
  float dropHit = step(32.0, b) * exp(-(b - 32.0) * 1.3);
  float form = smoothstep(12.0, 31.0, b);
  float release = smoothstep(47.0, 63.5, b);

  float qa = kick(bp, 5.0) * (build * 1.2 + dropHit * 1.6) + build * build * 0.3;
  vec2 shake = vec2(sin(TAU * b * 3.0) * 0.6 + sin(TAU * b * 7.0 + 1.3) * 0.4,
                    sin(TAU * b * 5.0 + 0.7) * 0.6 + sin(TAU * b * 11.0 + 2.1) * 0.4) * 0.008 * qa;
  vec2 q = (uv0 - 0.5 + shake) * vec2(asp, 1.0);

  // swirl amplitude: wild → knotted into the word → wild again (equal at both ends = seamless)
  float amp = 0.55 * (1.0 - form) + 0.55 * release + 0.07;
  // blast: radial push on the drop, small pushes on peak kicks
  float push = dropHit * 0.22 + peak * kick(bp, 5.0) * 0.03;
  vec2 qp = q - normalize(q + 1e-4) * push * smoothstep(0.0, 0.4, length(q));

  float blur = 2.6 + amp * 5.0 + dropHit * 2.0;               // feathered, diffusing edges
  float red  = inkAt(qp, amp, 0.0, blur);
  float blue = inkAt(qp * 1.04 + vec2(0.02, -0.015), amp * 1.25 + 0.03, 3.7, blur + 0.8);
  float tex = loopFbm(warp(qp * 2.5, 0.3, 9.1) * 3.0, vec2(8.0), vec2(0.0, 1.0), 3.0, 5);   // tendrils inside the ink
  float redCov = smoothstep(0.03, 0.9, red), bluCov = smoothstep(0.05, 0.9, blue);
  red = redCov * (0.45 + 0.75 * tex);
  blue = smoothstep(0.05, 0.9, blue) * (0.55 + 0.45 * peak) * (0.5 + 0.7 * (1.0 - tex));
  blue *= 1.0 - 0.75 * smoothstep(0.2, 0.6, red);                 // blue coils around the red, not on top

  // ---- water ----
  vec3 col = mix(vec3(0.0), BLUE * 0.05 + BURG * 0.05, smoothstep(-0.6, 0.6, q.y + 0.2 * sin(q.x)));
  float mote = step(0.996, hash12(floor(uv0 * uRes / 2.0))) * (0.5 + 0.5 * sin(TAU * uPhase * 4.0 + hash12(floor(uv0 * uRes / 2.0) + 1.0) * 40.0));
  col += SOFT * mote * 0.25;

  // ---- inks: thin = glowing (scatter), thick = deep (absorb) ----
  vec3 redCol = mix(RED * 1.15, BURG * 0.8, smoothstep(0.35, 0.95, red));
  vec3 bluCol = mix(BLUE * 1.1, BLUE * 0.3, smoothstep(0.35, 0.95, blue));
  float rimR = redCov * (1.0 - redCov) * 4.0, rimB = bluCov * (1.0 - bluCov) * 4.0 * (1.0 - redCov);
  col = mix(col, bluCol, blue * 0.9);
  col = mix(col, redCol, clamp(redCov * (0.75 + 0.3 * tex), 0.0, 0.95));
  col += PINK * pow(rimR, 2.0) * 0.6 * (1.0 + kick(bp, 4.0) * (peak + build));
  col += mix(BLUE, WHITE, 0.3) * rimB * 0.3;
  // where they touch: white-hot friction
  col += WHITE * (rimR * rimB) * 0.8 * (0.4 + peak);

  col = mix(col, WHITE * 2.5, step(32.0, b) * smoothstep(0.2, 0.0, b - 32.0));

  col = aces(col * 1.1);
  col *= mix(0.2, 1.0, vignette(uv0 - 0.5, 0.3, 0.95));
  col = crushBlacks(col, 0.01);
  fragColor = vec4(grain(col, 0.025), 1.0);
}
