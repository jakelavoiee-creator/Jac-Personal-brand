// phrases: BLG
// sdf: on
// 25 / BLG MOLTEN: a white-hot stream pours the letters like a foundry; the drop strikes it, it cools to chrome, then melts away   (energy 5→10→6)
// North star: heat and weight. Dark empty moulds; a white-hot metal stream pours left → right, the metal cooling through
//             soft pink, hot pink, blood red into dark chrome with molten cracks. The drop re-strikes it white-hot with a spray
//             of sparks; kicks pulse heat through the cracks; the outro melts the letters into drips that sag off the floor.
// Zones:   [foundry: black, faint heat haze, mould outlines]  [pour: stream + splash glow]  [metal: heat ramp → chrome reflections]
//          [cracks: glowing fbm veins]  [sparks: ballistic streaks]
// Story:   1-8 POUR (left → right, quake 5-8) · 9 STRIKE (white-hot + sparks) · 9-12 COOL (heat pulses per kick) · 13-16 MELT → empty moulds
// Palette: black · burgundy · blood red · hot pink · soft pink · electric blue (reflections) · white-hot

#ifndef TAPS
#define TAPS 2
#endif
const vec3 WHITE = vec3(1.0, 0.95, 0.97);
const vec3 RED   = vec3(0.88, 0.06, 0.18);
const vec3 PINK  = vec3(1.0, 0.18, 0.53);
const vec3 SOFT  = vec3(1.0, 0.62, 0.78);
const vec3 BLUE  = vec3(0.12, 0.24, 1.0);
const vec3 BURG  = vec3(0.29, 0.016, 0.094);
const float FILL = 0.8, MAXH = 0.55;

float kick(float bp, float rel) { return (1.0 - exp(-bp * 40.0)) * exp(-bp * rel); }
float glyph(vec2 q) { float asp = uRes.x / uRes.y; return phraseDistQ(0, q / vec2(asp, 1.0) + 0.5, FILL, MAXH); }

// heat ramp: 0 cold → 1 white-hot, in the tension palette
vec3 heat(float T) {
  vec3 c = mix(BURG, RED, smoothstep(0.05, 0.3, T));
  c = mix(c, PINK, smoothstep(0.3, 0.55, T));
  c = mix(c, SOFT, smoothstep(0.55, 0.8, T));
  c = mix(c, WHITE, smoothstep(0.8, 1.0, T));
  return c * (0.2 + 2.6 * T * T);
}

vec3 render(vec2 uv0, float b) {
  float asp = uRes.x / uRes.y;
  float bp = fract(b);
  float build = smoothstep(16.0, 32.0, b) * step(b, 32.0);
  float peak = step(32.0, b) * step(b, 48.0);
  float dropHit = step(32.0, b) * exp(-(b - 32.0) * 1.4);
  float melt = smoothstep(48.0, 62.0, b);
  float W = FILL * asp * 0.5 + 0.02;                                   // half word width in q units
  float X = mix(-W, W, smoothstep(2.0, 30.0, b));                      // pour front

  float qa = kick(bp, 5.0) * (build * 1.2 + dropHit * 1.6 + peak * 0.4) + build * build * 0.35;
  vec2 shake = vec2(sin(TAU * b * 3.0) * 0.6 + sin(TAU * b * 7.0 + 1.3) * 0.4,
                    sin(TAU * b * 5.0 + 0.7) * 0.6 + sin(TAU * b * 11.0 + 2.1) * 0.4) * 0.009 * qa;
  vec2 q = (uv0 - 0.5 + shake) * vec2(asp, 1.0);
  float capH = phraseCapHalfQ(0, FILL, MAXH);

  // ---- foundry ----
  vec3 col = BURG * 0.08 * exp(-abs(q.y + capH) * 3.0);
  float dM = glyph(q);
  col += SOFT * 0.06 * exp(-abs(dM) * 500.0);                          // empty mould outline (static → seam safe)

  // ---- metal (sags while melting) ----
  float sag = melt * melt * (0.5 + 0.9 * loopFbm(vec2(q.x * 6.0, 0.0), vec2(16.0, 1.0), vec2(0.0), 1.0, 3)) * 1.4;
  vec2 qm = q + vec2(0.0, sag);
  float d = glyph(qm);
  float front = X + 0.015 * sin(qm.y * 40.0 + b * 6.0);
  float filled = smoothstep(0.0015, -0.0015, d) * smoothstep(0.003, -0.003, qm.x - front) * (1.0 - smoothstep(0.85, 1.0, melt));
  // temperature: hot when poured, cools; re-struck on the drop; kicks pulse it in the peak; melting re-heats
  float tf = mix(2.0, 30.0, clamp((qm.x + W) / (2.0 * W), 0.0, 1.0));
  float T = exp(-max(b - tf, 0.0) * 0.18) * step(tf, b + 0.001);
  T = max(T, step(32.0, b) * exp(-(b - 32.0) * 0.2));
  T = max(T, 0.15 + 0.55 * melt);
  // chrome when cool: SDF normal + studio env
  vec2 gd = vec2(glyph(qm + vec2(0.003, 0.0)) - glyph(qm - vec2(0.003, 0.0)), glyph(qm + vec2(0.0, 0.003)) - glyph(qm - vec2(0.0, 0.003))) / 0.006;
  float bev = smoothstep(0.0, 0.03, -d);
  vec3 n = normalize(vec3(gd * (1.0 - bev) * 1.2, 1.0));
  vec3 r = reflect(vec3(0.0, 0.0, -1.0), n);
  float hz = r.y + qm.y * 0.8;
  vec3 env = mix(BURG * 0.3, mix(PINK * 0.5, WHITE * 0.9, smoothstep(0.2, 0.7, hz)), smoothstep(-0.1, 0.3, hz)) + WHITE * exp(-abs(hz - 0.15) * 40.0) * 0.8 + BLUE * 0.2 * smoothstep(0.0, -0.5, hz);
  vec3 chrome = env * 0.75;
  // molten cracks: veins that keep glowing as it cools
  float cr = loopFbm(qm * 5.0, vec2(16.0, 8.0), vec2(0.0, 0.0), 2.0, 4);
  float vein = pow(1.0 - abs(cr - 0.5) * 2.0, 60.0);
  float veinHeat = clamp(T * 1.6 + 0.35 + 0.6 * kick(bp, 3.0) * (peak + build * 0.5), 0.0, 1.0);
  vec3 metal = mix(chrome, heat(T), smoothstep(0.08, 0.45, T));
  metal += heat(veinHeat) * vein * (1.0 - smoothstep(0.75, 0.95, T));
  // the pour front glows
  metal += heat(1.0) * exp(-abs(qm.x - front) * 60.0) * step(b, 30.0) * 0.4;
  col = mix(col, metal, filled);
  col += heat(clamp(T, 0.0, 1.0)) * exp(-max(d, 0.0) * 30.0) * 0.12 * T * filled;            // heat haze glow
  col += PINK * exp(-max(dM, 0.0) * 25.0) * 0.15 * T * step(0.5, filled + 0.5) * (1.0 - melt);

  // ---- pour stream ----
  float pour = step(2.0, b) * (1.0 - smoothstep(29.0, 30.5, b));
  float sx = X + 0.006 * sin(q.y * 50.0 + b * 9.0);
  float topSurf = capH;
  float stream = exp(-abs(q.x - sx) * 260.0) * step(-capH, q.y) * pour;
  col += heat(1.0) * stream * 0.9;
  col += heat(0.85) * exp(-length((q - vec2(X, -capH * 0.2)) * vec2(1.0, 0.6)) * 14.0) * pour * 0.35;   // splash glow

  // ---- sparks ----
  for (int i = 0; i < 26; i++) {
    float fi = float(i);
    float h1 = hash12(vec2(fi, 1.1)), h2 = hash12(vec2(fi, 2.3)), h3 = hash12(vec2(fi, 3.7));
    float isDrop = step(32.0, b) * step(b, 34.0);
    float t = isDrop > 0.5 ? b - 32.0 : fract(b * 0.5 + h3) * 2.0;
    vec2 o = isDrop > 0.5 ? vec2((h1 - 0.5) * 2.0 * W, (h2 - 0.5) * capH) : vec2(X, -capH * 0.3);
    vec2 v = vec2((h1 - 0.5) * 1.2, 0.5 + 0.8 * h2) * (isDrop > 0.5 ? 1.3 : 0.6);
    vec2 p = o + v * t - vec2(0.0, 1.2) * t * t;
    vec2 pv = v - vec2(0.0, 2.4) * t;
    vec2 tail = p - pv * 0.03;
    vec2 pa = q - tail, ba = p - tail;
    float sd = length(pa - ba * clamp(dot(pa, ba) / max(dot(ba, ba), 1e-6), 0.0, 1.0));
    float alive = (isDrop > 0.5 ? 1.0 : pour + peak * 0.6) * smoothstep(1.6, 0.4, t);
    col += heat(0.9) * smoothstep(0.004, 0.0, sd) * alive;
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
