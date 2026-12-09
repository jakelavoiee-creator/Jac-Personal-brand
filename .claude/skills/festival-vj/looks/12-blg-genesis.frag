// 12 / BLG GENESIS: particles in space become the name   (energy 4→10→6)   render with --text BLG
// North star: tens of thousands of anonymous particles drift through a blue abyss, spiral in, and become BLG.
// References: 02 neural abyss + amber specks · 04 particle filaments · 01 light surge on contact ·
//             06 rays from behind the form · 03 ink plumes · 07 negative flash.
// Zones:   [abyss: blue-black depth + slow neural filaments]
//          [particles: 120k GPU points: 85% own a home in BLG, 15% free dust + bokeh orbs]  [ink: plumes trailing off the letters]
//          [light: rays through the letters, colour flashes, earthquake camera]
// Story (16 bars):  1-4 FREE (anonymous drift)  ·  5-8 CONVERGE (spiral in, accelerating)
//                   9 LOCK (light surge + negative flash)  ·  9-12 HOLD (earthquake on every kick, rays strobe)
//                   13-16 DISSOLVE (ink plumes) → back to free at the seam
// Palette: abyss #01030C · deep blue #0A2CFF · electric cyan #3FD8FF · violet #7A3CFF · white-hot #EAF4FF · amber #FF7A1A

const vec3 ABYSS = vec3(0.004, 0.012, 0.047);
const vec3 BLUE  = vec3(0.04, 0.17, 1.0);
const vec3 CYAN  = vec3(0.25, 0.85, 1.0);
const vec3 VIOL  = vec3(0.48, 0.24, 1.0);
const vec3 HOT   = vec3(0.92, 0.96, 1.0);
const vec3 AMBER = vec3(1.0, 0.48, 0.10);

float T(vec2 uv, float lod) { return textureLod(uText, uv, lod).r; }

// formation curve: 0 free → 1 locked. Periodic: f(0) = f(1) = 0.
float formation(float ph) {
  float conv = smoothstep(0.24, 0.5, ph);
  conv = conv * conv * conv;                         // accelerating suck-in, snaps at the lock
  float diss = smoothstep(0.75, 0.99, ph);
  return conv * (1.0 - diss);
}

// divergence-free "ocean" flow (sum of travelling sine streams), loop-periodic
vec2 flow(vec2 x) {
  vec2 d = vec2(0.0);
  for (int i = 0; i < 5; i++) {
    float fi = float(i);
    float a = fi * 2.399 + 0.6;
    float fr = 1.6 + fi * 1.15;
    vec2 k = vec2(cos(a), sin(a)) * fr;
    float s = cos(dot(k, x) + cyc(1.0 + fi) + fi * 1.7);
    d += vec2(k.y, -k.x) / fr * s * (0.32 / (1.0 + fi * 0.8));
  }
  return d;
}

mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }

// hypnotic hue: drifts blue → violet → cyan around the loop, offset per grain / position
vec3 hypno(float k) {
  float h = fract(k);
  vec3 c = mix(BLUE, VIOL, smoothstep(0.0, 0.33, h));
  c = mix(c, CYAN, smoothstep(0.33, 0.66, h));
  return mix(c, BLUE, smoothstep(0.66, 1.0, h));
}

void main() {
  float asp = uRes.x / uRes.y;
  float f = formation(uPhase);
  float bp = beatPh();
  float beatInPhrase = mod(uBeat, 16.0);
  float hold = step(0.5, uPhase) * (1.0 - step(0.75, uPhase));

  // ---- camera: PULSE before the build, EARTHQUAKE through the build (bars 5-8) and on the drop ----
  float build = smoothstep(0.25, 0.5, uPhase) * (1.0 - step(0.5, uPhase));          // 0 -> 1 across the buildup
  float dropHit = step(0.5, uPhase) * exp(-(uBeat - 32.0) * 0.8);                  // the lock = the drop
  float quake = exp(-bp * 5.0) * (build * 1.2 + hold * 0.8 + dropHit * 1.5)        // hits on every kick
              + build * build * 0.35;                                               // + constant rumble rising into the drop
  float j = floor(uBeat * 32.0);                     // 128th-note jitter steps (deterministic, loop-safe)
  vec2 shake = vec2(sin(bp * TAU * 7.0) + (hash12(vec2(j, 1.0)) - 0.5) * 2.0,
                    sin(bp * TAU * 9.0 + 1.3) + (hash12(vec2(j, 2.0)) - 0.5) * 2.0) * 0.009 * quake;
  float tilt = (hash12(vec2(j, 3.0)) - 0.5) * 0.025 * quake;
  float calm = 1.0 - max(build, hold);
  float pulse = 1.0 - 0.03 * kickEnv(6.0) * calm;    // soft kick pump while calm

  vec2 frag = gl_FragCoord.xy;
  vec2 uv = frag / uRes;
  vec2 q = (uv - 0.5) * vec2(asp, 1.0);              // centred, aspect-correct (height = 1)
  q = rot(tilt) * q * pulse + shake;
  vec2 uvs = q / vec2(asp, 1.0) + 0.5;               // shaken uv

  // ---- abyss + hypnotic spiral warp + neural filaments ----
  float r = length(q);
  vec2 sw = rot(0.6 * sin(cyc(1.0)) * r + cyc(1.0) * 0.0) * q;
  float n = loopFbm(sw * 1.6, vec2(6.0, 4.0), vec2(1.0, 0.0), 3.0, 4);
  float fil = pow(1.0 - abs(2.0 * n - 1.0), 9.0);    // ridged → thin luminous tendrils (ref 02)
  vec3 col = mix(ABYSS, ABYSS * 3.0, smoothstep(1.0, 0.0, r));
  col += hypno(0.6 + n * 0.5 + uPhase) * fil * 0.22;

  // ---- particles (GPU pass: 120k points, see 12-blg-genesis.particles.vert) ----
  vec3 P = textureLod(uParticles, uvs, 0.0).rgb;
  vec3 bloom = textureLod(uParticles, uvs, 3.0).rgb * 0.9 + textureLod(uParticles, uvs, 5.0).rgb * 1.4;
  col += P * 1.1 + bloom;
  float grainCov = clamp(luma(P) * 2.0, 0.0, 1.0);
  float free = 1.0 - f;

  // ---- ink: the letters bleed plumes while dissolving (ref 03) ----
  float diss = smoothstep(0.75, 1.0, uPhase);
  float ink = 0.0;
  vec2 iv = flow(q * 1.3) * 0.06 + vec2(0.0, 0.03);
  for (int k = 0; k < 10; k++) {
    float fk = float(k);
    ink += T(uvs - iv * fk * (0.2 + 2.0 * diss) / vec2(asp, 1.0), 1.5 + fk * 0.3) * (1.0 - fk / 10.0);
  }
  ink *= 0.12 * (0.15 * f + diss * (1.0 - smoothstep(0.92, 1.0, uPhase)) * 1.4);
  col += mix(BLUE, VIOL, n) * ink;

  // solid core under the grains, only from the lock until the dissolve (no ghost before the reveal)
  float lock = smoothstep(0.497, 0.5, uPhase) * (1.0 - smoothstep(0.75, 0.82, uPhase));
  float solid = T(uvs, 0.0) * lock;
  col = mix(col, mix(hypno(uPhase + uv.x * 0.3), HOT, 0.6), solid * 0.3 * (1.0 - grainCov * 0.5));

  // ---- rays bursting from behind the name, strobing on beats while locked (ref 06) ----
  vec2 lc = vec2(0.5, 0.5);
  vec2 stepv = (uvs - lc) * (0.5 / 20.0);
  vec2 s = uvs; float w = 1.0; float rays = 0.0;
  for (int k = 0; k < 20; k++) { s -= stepv; rays += T(s, 3.0) * w; w *= 0.9; }
  float strobe = 0.4 + 0.6 * exp(-bp * 4.0);
  float surgeR = (uBeat >= 32.0 ? exp(-(uBeat - 32.0) * 1.5) : 0.0);
  col += mix(CYAN, HOT, 0.4) * rays * (0.045 * lock * strobe + 0.14 * surgeR);

  // ---- colour flashes ----
  // lock moment (beat 32): light surge + 2-frame negative (refs 01 + 07)
  float lockT = max(uBeat - 32.0, -1.0);           // clamp: avoids exp() overflow before the lock
  float surge = (lockT >= 0.0 ? exp(-lockT * 2.5) : 0.0);
  col += HOT * surge * (0.25 * exp(-lockT * 6.0) + 0.5 * T(uvs, 5.0));   // burst from the letters, brief wall pop
  float neg = step(0.0, lockT) * step(lockT, 0.07);
  col = mix(col, vec3(1.0) - vec3(luma(col)), neg);
  // phrase downbeats (beats 0, 16, 48): saturated full-wall colour flash, a new colour each time
  float phraseIdx = floor(uBeat / 16.0);
  vec3 flashCol = phraseIdx < 0.5 ? BLUE : phraseIdx < 1.5 ? AMBER : phraseIdx < 2.5 ? HOT : VIOL;
  float pf = smoothstep(0.22, 0.0, bp) * step(beatInPhrase, 1.0) * (1.0 - step(1.5, phraseIdx) * step(phraseIdx, 2.5));
  col = mix(col, flashCol * 1.2, pf * 0.85);
  // every other bar: softer tint pulse in the hypnotic hue
  float barFlash = smoothstep(0.15, 0.0, bp) * step(mod(uBeat, 8.0), 1.0) * (1.0 - step(beatInPhrase, 1.0));
  col += hypno(uPhase * 3.0 + 0.5) * barFlash * 0.35;

  // chromatic split rides the quake
  col *= 1.0 + 0.15 * exp(-bp * 6.0) * hold;
  col = aces(col * 1.1);
  col *= mix(0.2, 1.0, vignette(q, 0.35, 1.2));
  col = crushBlacks(col, 0.01);
  col = grain(col, 0.02);
  fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
