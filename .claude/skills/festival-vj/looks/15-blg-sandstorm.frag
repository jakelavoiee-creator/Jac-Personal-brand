// 15 / BLG SANDSTORM: a desert storm builds the name, then the wind takes it   (energy 5→10→7)   render with --text BLG
// North star: a crimson storm under an electric-blue dusk: euphoric, charged. A sandstorm roars across the wall, the grains settle into a lit sand sculpture of BLG,
//             it shudders on every kick, and a gust erodes it, grain by grain, left to right.
// Zones:   [sky: blue-black zenith → burnt horizon, low sun behind the letters]  [dust: 3 parallax storm layers]
//          [grains: 200k GPU particles with motion streaks]  [light: sun rays through the dust, rim light sweep]
// Story:   1-4 STORM (pulse) · 5-8 SETTLE = build (earthquake ramps) · 9 DROP (sun flare + hit) · 9-12 SCULPTURE (quake per kick)
//          13-16 EROSION (gust, dust plume) → storm again at the seam
// Palette (tension): black · burgundy #4A0418 · blood red #E0102F · hot pink #FF2E88 · soft pink #FF9EC8 · electric blue #1E3CFF · white-hot #FFF0F5

const vec3 ZEN  = vec3(0.004, 0.006, 0.03);    // blue-black zenith
const vec3 DUSK = vec3(0.015, 0.025, 0.16);    // electric dusk (dark: colour lives in the light)
const vec3 BURN = vec3(0.12, 0.006, 0.04);     // burgundy horizon band
const vec3 SAND = vec3(0.88, 0.06, 0.18);      // blood red dust
const vec3 GOLD = vec3(1.0, 0.18, 0.53);       // hot pink sun
const vec3 SUNW = vec3(1.0, 0.94, 0.96);       // white-hot
const vec3 BLUE = vec3(0.12, 0.24, 1.0);       // electric blue
const vec3 PINK = vec3(1.0, 0.62, 0.78);       // soft pink

#define PI_HALF_BEAT 1.5707963
void main() {
  vec2 uv0 = gl_FragCoord.xy / uRes;
  float asp = uRes.x / uRes.y;
  float bp = beatPh();

  // ---- energy grammar ----
  float build = smoothstep(16.0, 32.0, uBeat) * step(uBeat, 32.0);
  float sculpt = step(32.0, uBeat) * step(uBeat, 48.0);
  float erosion = smoothstep(48.0, 52.0, uBeat);
  float dropHit = step(32.0, uBeat) * exp(-(uBeat - 32.0) * 0.9);
  float j = floor(uBeat * 32.0);
  float quake = exp(-bp * 5.0) * (build * 1.2 + sculpt * 0.8 + dropHit * 1.6) + build * build * 0.35;
  vec2 shake = vec2(hash12(vec2(j, 1.0)) - 0.5, hash12(vec2(j, 2.0)) - 0.5) * 0.018 * quake;
  float calm = 1.0 - max(build, sculpt);
  vec2 uv = (uv0 - 0.5) * (1.0 - 0.02 * kickEnv(6.0) * calm) + 0.5 + shake;
  vec2 q = (uv - 0.5) * vec2(asp, 1.0);

  // ---- sky + low sun behind the letters ----
  vec3 col = mix(vec3(0.0), BURN, exp(-abs(q.y + 0.05) * 7.0));          // black floor + thin burgundy horizon
  col += DUSK * smoothstep(0.0, 0.4, q.y) * (1.0 - smoothstep(0.35, 0.6, q.y));
  col = mix(col, ZEN, smoothstep(0.4, 0.6, q.y));
  vec2 sunP = vec2(0.42 + 0.08 * sin(cyc(1.0)), 0.3);                      // high right, clear of the letters
  float sd = length(q - sunP);
  float sun = smoothstep(0.075, 0.06, sd) + 0.35 * exp(-sd * 9.0) + 0.04 * exp(-sd * 2.5);
  col += mix(GOLD, SUNW, smoothstep(0.1, 0.0, sd)) * sun * (0.7 + 0.6 * dropHit);
  // anamorphic flare streak on the drop
  col += vec3(0.4, 0.6, 1.0) * exp(-abs(q.y - sunP.y) * 90.0) * exp(-abs(q.x - sunP.x) * 1.2) * (0.15 + 1.2 * dropHit);

  // ---- dust: three parallax storm layers blowing left → right (whole tiles per loop = seamless) ----
  float storm = 1.0 - 0.75 * sculpt + 0.6 * erosion * (1.0 - smoothstep(60.0, 64.0, uBeat));
  float dustSum = 0.0;
  for (int l = 0; l < 3; l++) {
    float fl = float(l);
    float sc = 1.2 + fl * 1.1;
    float d = loopFbm(q * sc + vec2(0.0, fl * 3.1), vec2(6.0, 3.0) * (1.0 + fl), vec2(-(2.0 + fl * 2.0), 0.0), 2.0 + fl, 5);
    d = smoothstep(0.35, 0.85, d) * (0.6 - fl * 0.12);
    dustSum += d;
    col += mix(BURN, SAND, 0.2 + 0.4 * d) * (0.12 + 0.12 * fl) * d * storm;   // dust is lit haze, not a fill
  }

  // ---- sun rays through the dust (radial march toward the sun) ----
  vec2 sunUV = sunP / vec2(asp, 1.0) + 0.5;
  vec2 stp = (uv - sunUV) / 28.0;
  vec2 s = uv; float rays = 0.0, w = 1.0;
  for (int k = 0; k < 28; k++) {
    s -= stp;
    vec2 sq = (s - 0.5) * vec2(asp, 1.0);
    float occl = textureLod(uParticles, s, 3.0).r * 2.0;     // grains + letters block the sun
    float lightHere = exp(-length(sq - sunP) * 4.0);
    rays += lightHere * (1.0 - clamp(occl, 0.0, 1.0)) * w;
    w *= 0.93;
  }
  col += GOLD * rays * 0.012 * (0.6 + 0.8 * dustSum) * (1.0 + dropHit * 2.0);

  // ---- grains ----
  vec3 P = textureLod(uParticles, uv, 0.0).rgb;
  vec3 bloom = textureLod(uParticles, uv, 2.5).rgb * 0.35 + textureLod(uParticles, uv, 4.5).rgb * 0.8 * sculpt;   // wide glow only on the sculpture
  col += P * 1.1 + bloom;

  // ---- light (euphoric) ----
  // build: two white beams sweeping up from the floor, faster each bar
  float sweep = build * (0.5 + 0.5 * sin(uBeat * TAU * 0.5 + q.x * 2.0));
  for (int b = 0; b < 2; b++) {
    float side = b == 0 ? -1.0 : 1.0;
    vec2 o = vec2(side * 0.6, -0.6);
    float ang = side * (0.35 + 0.3 * sin(uBeat * PI_HALF_BEAT + float(b)));
    vec2 dir = vec2(sin(ang) * -side, cos(ang));
    vec2 v = q - o; float t = max(dot(v, dir), 0.0);
    float beam = smoothstep(0.02 + t * 0.06, 0.0, length(v - dir * t)) * exp(-t * 0.8);
    col += mix(PINK, SUNW, 0.5) * beam * build * 0.9;
  }
  // drop: radial light explosion + starburst spikes from the sun
  float ang = atan(q.y - sunP.y, q.x - sunP.x);
  float spikes = pow(abs(cos(ang * 6.0 + cyc(2.0))), 40.0) + pow(abs(cos(ang * 11.0 - cyc(3.0))), 80.0) * 0.6;
  col += SUNW * spikes * exp(-sd * 2.0) * (0.25 * sculpt * exp(-bp * 4.0) + 2.0 * dropHit);
  col += mix(GOLD, SUNW, 0.6) * exp(-sd * 1.2) * dropHit * 1.2;
  // every kick in the sculpture: blue lens ghost across the wall
  col += BLUE * exp(-length(q + sunP * 1.6) * 14.0) * sculpt * exp(-bp * 6.0) * 1.5;

  // ---- flashes ----
  float pf = smoothstep(0.2, 0.0, bp) * step(mod(uBeat, 16.0), 1.0);
  float pIdx = floor(uBeat / 16.0);
  vec3 fc = pIdx < 0.5 ? SAND : pIdx < 1.5 ? BLUE : pIdx < 2.5 ? SUNW : GOLD;   // red · blue · white (drop) · pink
  col = mix(col, fc, pf * (pIdx > 1.5 && pIdx < 2.5 ? 0.85 : 0.5));

  col = aces(col);
  col *= mix(0.12, 1.0, vignette(q, 0.35, 1.2));
  col = crushBlacks(col, 0.008);
  col = grain(col, 0.03);
  fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
