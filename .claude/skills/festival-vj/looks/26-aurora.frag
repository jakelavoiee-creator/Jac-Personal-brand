// 26 / AURORA: hot-pink and electric-blue aurora curtains ripple to the beat over a black sky   (energy 3→10→6)   no text
// North star: falling in love under a sky that dances. Layered aurora curtains with vertical ray striations ripple to the
//             groove; the build pulls them taller and faster; the drop flares a corona straight overhead (the curtains converge
//             to a zenith point) with a white flash; the peak strobes curtain hue per bar. Mirror lake reflection at the bottom.
// Zones:   [sky: black, stars]  [curtains: 4 layers, fbm base line, ray striations, colour by height]  [corona: radial rays on the drop]
//          [lake: mirrored, rippled]
// Story:   1-4 DRIFT · 5-8 RISE (taller, faster, quake) · 9 CORONA · 9-12 DANCE (pulse per kick, hue per bar) · 13-16 FADE → seam
// Palette: black · burgundy · blood red · hot pink · soft pink · electric blue · white-hot

const vec3 WHITE = vec3(1.0, 0.95, 0.97);
const vec3 RED   = vec3(0.88, 0.06, 0.18);
const vec3 PINK  = vec3(1.0, 0.18, 0.53);
const vec3 SOFT  = vec3(1.0, 0.62, 0.78);
const vec3 BLUE  = vec3(0.12, 0.24, 1.0);
const vec3 BURG  = vec3(0.29, 0.016, 0.094);

float kick(float bp, float rel) { return (1.0 - exp(-bp * 40.0)) * exp(-bp * rel); }

vec3 sky(vec2 q, float b, bool lake) {
  float bp = fract(b);
  float build = smoothstep(16.0, 32.0, b) * step(b, 32.0);
  float peak = step(32.0, b) * step(b, 48.0);
  float dropHit = step(32.0, b) * exp(-(b - 32.0) * 1.0);
  float fade = smoothstep(52.0, 63.0, b);
  float energy = (0.55 + 0.45 * build + 0.6 * peak + dropHit) * (1.0 - 0.55 * fade);

  vec3 col = vec3(0.0);
  float st = hash12(floor((q + 2.0) * 300.0));
  col += WHITE * step(0.997, st) * (0.5 + 0.5 * sin(TAU * b / 8.0 + st * 60.0)) * 0.5 * smoothstep(-0.1, 0.4, q.y);

  for (int l = 0; l < 4; l++) {
    float fl = float(l);
    float sp = 1.0 + fl * 0.5;
    // base line of the curtain: slow fbm wave, whole cycles per loop
    float base = -0.05 + 0.1 * fl + 0.18 * (loopFbm(vec2(q.x * (0.8 + fl * 0.3) + fl * 3.0, 0.0), vec2(4.0 + fl, 1.0), vec2(1.0 + fl, 0.0), 2.0, 4) - 0.5);
    base += 0.03 * sin(q.x * 6.0 + TAU * b / 4.0 * sp) * (1.0 + kick(bp, 3.0) * (peak + build));
    // drop: curtains converge toward the zenith
    vec2 qq = q;
    qq.x = mix(q.x, q.x * (1.0 - 0.6 * smoothstep(0.0, 0.6, q.y)), dropHit);
    float h = qq.y - base;
    float height = 0.1 + 0.08 * build + 0.1 * peak + 0.25 * dropHit + 0.04 * fl;
    float curtain = smoothstep(-0.01, 0.02, h) * exp(-max(h, 0.0) / height);
    // vertical ray striations that shimmer
    float rays = loopFbm(vec2(qq.x * (30.0 + fl * 12.0), h * 2.0), vec2(64.0, 4.0), vec2(0.0, -1.0 - fl), 4.0, 3);
    rays = 0.35 + 0.9 * smoothstep(0.35, 0.8, rays);
    float fold = 0.35 + 0.65 * pow(0.5 + 0.5 * sin(qq.x * (9.0 + fl * 4.0) + TAU * b / 8.0 * sp + fl), 3.0);   // edge-on folds blaze
    float gaps = smoothstep(0.38, 0.62, loopFbm(vec2(qq.x * 1.4 + fl * 7.0, 0.0), vec2(4.0, 1.0), vec2(-1.0 - fl, 0.0), 2.0, 3));   // dark sky between ribbons
    // colour by height and layer; the peak rotates hue per bar
    float rot = peak * floor(b / 4.0);
    float sel = mod(fl + rot, 3.0);
    vec3 lo = sel < 1.0 ? PINK : sel < 2.0 ? BLUE : RED;
    vec3 hi = sel < 1.0 ? BLUE : sel < 2.0 ? SOFT : PINK;
    vec3 c = mix(lo, hi, smoothstep(0.0, height * 1.5, h));
    c = mix(c, WHITE, exp(-max(h, 0.0) * 60.0) * 0.6);                     // bright lower hem
    col += c * curtain * rays * fold * gaps * energy * 1.6 * (0.45 - fl * 0.06) * (1.0 + 0.6 * kick(bp, 4.0));
  }
  // corona: radial rays from the zenith on the drop
  vec2 z = q - vec2(0.0, 0.62);
  float a = atan(z.y, z.x);
  float cor = pow(0.5 + 0.5 * sin(a * 40.0 + loopFbm(vec2(a * 4.0, 0.0), vec2(8.0, 1.0), vec2(0.0), 2.0, 2) * 6.0), 6.0) * exp(-length(z) * 1.5);
  col += mix(PINK, WHITE, 0.4) * cor * dropHit * 1.4;
  return col;
}

void main() {
  vec2 uv0 = gl_FragCoord.xy / uRes;
  float asp = uRes.x / uRes.y;
  float b = uBeat, bp = fract(b);
  float build = smoothstep(16.0, 32.0, b) * step(b, 32.0);
  float dropHit = step(32.0, b) * exp(-(b - 32.0) * 1.4);
  float qa = kick(bp, 5.0) * (build * 1.1 + dropHit * 1.4) + build * build * 0.3;
  vec2 shake = vec2(sin(TAU * b * 3.0) * 0.6 + sin(TAU * b * 7.0 + 1.3) * 0.4,
                    sin(TAU * b * 5.0 + 0.7) * 0.6 + sin(TAU * b * 11.0 + 2.1) * 0.4) * 0.007 * qa;
  vec2 q = (uv0 - 0.5 + shake) * vec2(asp, 1.0);

  float horizon = -0.18;
  vec3 col;
  if (q.y > horizon) {
    col = sky(q, b, false);
    col += BURG * 0.15 * exp(-(q.y - horizon) * 8.0);                       // horizon glow
  } else {
    // lake: mirrored sky with ripples
    float dy = horizon - q.y;
    vec2 rq = vec2(q.x + 0.006 * sin(dy * 120.0 - TAU * b * 0.5), horizon + dy * 1.3);
    col = sky(rq, b, true) * 0.45 * exp(-dy * 2.5);
    col += WHITE * exp(-abs(q.y - horizon) * 300.0) * 0.08;
  }
  col = mix(col, WHITE * 2.2, step(32.0, b) * smoothstep(0.18, 0.0, b - 32.0));
  col = aces(col * 1.1);
  col *= mix(0.25, 1.0, vignette(uv0 - 0.5, 0.3, 0.95));
  col = crushBlacks(col, 0.01);
  fragColor = vec4(grain(col, 0.025), 1.0);
}
