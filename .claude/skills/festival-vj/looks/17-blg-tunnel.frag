// phrases: B|L|G|BLG|ALL|I|WANT|NEED|IS
// sdf: on
// 17 / BLG WORD TUNNEL: a chrome cathedral at warp speed   (energy 6→10→10)
// North star: the camera flies down an endless neon tunnel; giant liquid-chrome words hang in its path. On each kick the camera
//             surges and the word splits open like gates as we punch through. Holy-shit scale, liquid-smooth motion.
// Zones:   [words: SDF-extruded chrome, mirror reflections, bevel highlights]  [tunnel: glossy black walls, mirror floor,
//          neon rings + rails]  [air: fog + volumetric ring glow]  [light: end-of-tunnel white, drop flash, ring pulses]
// Story:   1-4 GLIDE (a word every 2 beats: ALL I WANT IS BLG / ALL I NEED…) · 5-8 BUILD (a word per beat, B·L·G, fluid quake)
//          9 DROP (smash through BLG + flash) · 9-12 PEAK (a word per beat) · 13-16 WARP (8th notes: B L G BLG ×8) → seam
// Palette: black · burgundy #4A0418 · blood red #E0102F · hot pink #FF2E88 · soft pink #FF9EC8 · electric blue #1E3CFF · white-hot
// Phrase ids: 0 B · 1 L · 2 G · 3 BLG · 4 ALL · 5 I · 6 WANT · 7 NEED · 8 IS

#ifndef TAPS
#define TAPS 3          // motion-blur taps (shutter); 1 = fastest preview
#endif

const vec3 WHITE = vec3(1.0, 0.95, 0.97);
const vec3 RED   = vec3(0.88, 0.06, 0.18);
const vec3 PINK  = vec3(1.0, 0.18, 0.53);
const vec3 SOFT  = vec3(1.0, 0.62, 0.78);
const vec3 BLUE  = vec3(0.12, 0.24, 1.0);
const vec3 BURG  = vec3(0.29, 0.016, 0.094);

const float D  = 6.0;              // spacing between word gates
const float HX = 2.9, HY = 1.65;   // tunnel half-size
const float DEPTH = 0.16;          // word half-thickness
const float REST = 0.62;           // camera rests this fraction of D in front of the next word

// 72 gates per loop
const int SEQ[72] = int[72](
  4,5,6,8,3, 4,5,7,                                  // glide  (slots 0-7):  ALL I WANT IS BLG / ALL I NEED
  8,3, 0,1,2, 0,1,2, 3,3, 0,1,2,3, 3,3,              // build  (8-23):       IS BLG · B L G · B L G · BLG BLG · B L G BLG · BLG BLG
  3,4,5,6,8,3, 4,5,7,8,3, 0,1,2,3,3,                 // peak   (24-39):      BLG! ALL I WANT IS BLG / ALL I NEED IS BLG / B L G BLG BLG
  0,1,2,3, 0,1,2,3, 0,1,2,3, 0,1,2,3,                // warp   (40-71):      B L G BLG ×8
  0,1,2,3, 0,1,2,3, 0,1,2,3, 0,1,2,3);

mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float kick(float bp, float rel) { return (1.0 - exp(-bp * 40.0)) * exp(-bp * rel); }
// surge: violent start on the kick, glides to rest; a little constant creep so the camera never dies
float surge(float f) { return mix(f, 1.0 - pow(1.0 - f, 5.0), 0.85); }

// camera position in gates (integer at every rest point; 72 at the loop end → seamless)
float slotPos(float b) {
  if (b < 16.0) return floor(b / 2.0) + surge(fract(b / 2.0));
  if (b < 32.0) return 8.0 + floor(b - 16.0) + surge(fract(b));
  if (b < 48.0) return 24.0 + floor(b - 32.0) + surge(fract(b));
  return 40.0 + floor((b - 48.0) * 2.0) + surge(fract(b * 2.0));
}

vec3 tintOf(int k) {
  int m = int(mod(float(k), 4.0));
  return m == 0 ? PINK : m == 1 ? WHITE : m == 2 ? RED : BLUE;
}

// ---------- scene ----------
float gCZ;   // camera z for this tap

float wordD(vec3 p, out int kOut) {
  float k = floor(p.z / D + 0.5);
  kOut = int(k);
  int id = SEQ[int(mod(k, 72.0))];
  float zk = k * D;
  vec2 xy = rot(0.06 * sin(TAU * k * 7.0 / 72.0)) * p.xy;
  // scale: words ~ 4.4 wide, single letters capped by height
  float W = min(4.4 / max(uAtlasW[id], 1e-3), 2.3 * 3.5556 / 0.75);
  // gate split as the camera arrives
  float open = smoothstep(0.5 * D, 0.02 * D, zk - gCZ) * 0.5 * W * max(uAtlasW[id], 0.25);
  float ax = abs(xy.x);
  float xs = sign(xy.x) * max(ax - open, 0.0);
  vec2 b = vec2(xs / W + 0.5, xy.y / (W / 3.5556) + 0.5);
  float d2 = phraseSDF(id, b) * W + max(open - ax, 0.0);
  float dz = abs(p.z - zk) - DEPTH;
  vec2 w = vec2(d2, dz);
  return min(max(w.x, w.y), 0.0) + length(max(w, 0.0)) - 0.025;   // rounded bevel
}
float wallD(vec3 p) { return min(HX - abs(p.x), HY - abs(p.y)); }

float mapD(vec3 p, out float mat, out int k) {
  float dw = wordD(p, k);
  float dt = wallD(p);
  mat = dw < dt ? 1.0 : 0.0;
  return min(dw, dt);
}

vec3 wordNormal(vec3 p) {
  int k; vec2 e = vec2(0.004, 0.0);
  return normalize(vec3(wordD(p + e.xyy, k) - wordD(p - e.xyy, k),
                        wordD(p + e.yxy, k) - wordD(p - e.yxy, k),
                        wordD(p + e.yyx, k) - wordD(p - e.yyx, k)));
}

// chrome environment: tunnel-coloured horizon, white zenith, sharp horizon line, light at the end of the tunnel
vec3 env(vec3 r, vec3 neon) {
  float h = r.y;
  vec3 c = h > 0.0 ? mix(neon * 0.9, neon * 0.25, smoothstep(0.1, 0.9, h)) + WHITE * exp(-abs(h - 0.55) * 18.0) * 1.2 : neon * 0.05 * (1.0 - smoothstep(0.0, 0.7, -h));
  c += WHITE * exp(-abs(h) * 40.0) * 2.2;
  c += WHITE * pow(max(r.z, 0.0), 40.0) * 3.0;
  c += neon * pow(max(abs(r.x), 0.0), 12.0) * 1.2;
  return c;
}

// neon on the walls: square rings between gates + 4 rails along z
vec3 wallLight(vec3 p, float b, vec3 neon) {
  float zr = p.z / D - 0.5;
  float ring = exp(-abs(fract(zr + 0.5) - 0.5) * D * 30.0);
  float bp = fract(b);
  float pulse = 0.7 + 2.0 * kick(bp, 4.0);
  // build: rings strobe in sequence toward the camera
  float build = smoothstep(16.0, 32.0, b) * step(b, 32.0);
  pulse += build * 2.0 * step(0.5, fract(floor(zr) * 0.25 - b * 2.0));
  float rails = exp(-abs(abs(p.y) - HY * 0.55) * 80.0) * step(HX - 0.01, abs(p.x))
              + exp(-abs(abs(p.x) - HX * 0.6) * 80.0) * step(HY - 0.01, abs(p.y));
  float dash = 0.6 + 0.4 * step(0.5, fract(p.z * 0.5 - b * 2.0));       // rail dashes run at 2 per beat
  return neon * ring * pulse * 1.6 + mix(neon, WHITE, 0.5) * rails * dash * 0.9;
}

vec3 render(vec2 uv0, float b) {
  float asp = uRes.x / uRes.y;
  float bp = fract(b);
  float build = smoothstep(16.0, 32.0, b) * step(b, 32.0);
  float peak = step(32.0, b) * step(b, 48.0);
  float warp = step(48.0, b);
  float dropHit = step(32.0, b) * exp(-(b - 32.0) * 1.6);

  float s = slotPos(b);
  gCZ = (s - REST) * D;
  int curK = int(floor(s + 0.5));
  vec3 neon = mix(tintOf(int(floor(s)) + 2), tintOf(int(floor(s)) + 3), smoothstep(0.3, 0.7, fract(s)));
  neon = mix(neon, PINK, 0.25);

  // camera: fluid quake + roll; FOV widens on each surge (speed)
  float qa = kick(bp, 5.0) * (build * 1.3 + peak * 0.6 + dropHit * 1.5 + warp * 0.5) + build * build * 0.4;
  vec2 shake = vec2(sin(TAU * b * 3.0) * 0.6 + sin(TAU * b * 7.0 + 1.3) * 0.4,
                    sin(TAU * b * 5.0 + 0.7) * 0.6 + sin(TAU * b * 11.0 + 2.1) * 0.4) * 0.02 * qa;
  float vel = 1.0 - smoothstep(0.0, 0.35, fract(s));             // high right after each kick
  vec2 q = (uv0 - 0.5) * vec2(asp, 1.0);
  q = rot(0.05 * sin(TAU * b / 16.0) + 0.03 * sin(TAU * b / 4.0) * (build + warp)) * q;
  vec3 ro = vec3(shake + vec2(0.25 * sin(TAU * b / 32.0), 0.12 * sin(TAU * b / 16.0)), gCZ);
  vec3 rd = normalize(vec3(q, 1.15 - 0.35 * vel * (0.5 + warp + build)));

  // ---- march ----
  float t = 0.02, mat = 0.0, glow = 0.0, halo = 0.0; int k = 0; int hk = 0;
  bool hit = false;
  for (int i = 0; i < 110; i++) {
    vec3 p = ro + rd * t;
    float d = mapD(p, mat, k);
    // volumetric ring haze: light scattered near each ring plane
    float zr = abs(fract(p.z / D) - 0.5) * D;
    glow += exp(-zr * 6.0) * exp(-wallD(p) * 3.0) * 0.015 * d;
    int kk; float dw = wordD(p, kk);
    halo += exp(-dw * 10.0) * 0.03 * exp(-t * 0.04); hk = kk;
    if (d < 0.0008 * t) { hit = true; break; }
    t += d * 0.9;
    if (t > 70.0) break;
  }
  vec3 p = ro + rd * t;
  vec3 col;
  if (!hit) {
    col = WHITE * 2.0;                                           // end of the tunnel
  } else if (mat > 0.5) {
    vec3 n = wordNormal(p);
    vec3 r = reflect(rd, n);
    float fres = pow(1.0 - max(dot(-rd, n), 0.0), 3.0);
    vec3 tint = tintOf(k);
    col = env(r, tint) * mix(tint, vec3(1.0), 0.15 + 0.6 * fres) * 1.3;
    col += wallLight(p + n * 0.5, b, neon) * 0.15;                // rings light the chrome
    // gate punch: the word blooms as the camera crosses it
    float cross = exp(-abs(p.z - gCZ) * 2.0) * (1.0 - smoothstep(0.0, 0.25, fract(s)));
    col += tint * cross * 1.5;
  } else {
    // walls: glossy black + neon; the floor is a mirror (second march, words + walls)
    col = vec3(0.006) + wallLight(p, b, neon);
    if (p.y < -HY + 0.02) {
      vec3 r2 = reflect(rd, vec3(0.0, 1.0, 0.0));
      float t2 = 0.02; float m2 = 0.0; int k2 = 0; bool h2 = false;
      for (int i = 0; i < 56; i++) {
        float d = mapD(p + r2 * t2, m2, k2);
        if (d < 0.002 * t2) { h2 = true; break; }
        t2 += d * 0.9;
        if (t2 > 40.0) break;
      }
      vec3 p2 = p + r2 * t2;
      vec3 rc = !h2 ? WHITE : (m2 > 0.5 ? env(reflect(r2, wordNormal(p2)), neon) * mix(tintOf(k2), vec3(1.0), 0.4) : wallLight(p2, b, neon));
      float ff = 0.25 + 0.5 * pow(1.0 - max(-rd.y, 0.0), 4.0);
      col += rc * ff * exp(-t2 * 0.08) * (0.85 + 0.15 * sin(p.x * 40.0 + p.z * TAU / D * 2.0));   // brushed ripples
    }
  }

  // fog + haze + light at the end of the tunnel
  float fog = 1.0 - exp(-t * 0.045);
  col = mix(col, mix(BURG, neon, 0.25) * 0.25 + WHITE * 0.15 * pow(max(rd.z, 0.0), 60.0), fog);
  col += neon * glow * (1.0 + 2.0 * kick(bp, 4.0));
  col += tintOf(curK) * halo * (0.6 + 1.2 * kick(bp, 5.0));          // letters burn into the air

  // drop: white flash (single, ≤ 1/s) that decays into a pink burn
  col = mix(col, WHITE * 3.0, step(32.0, b) * smoothstep(0.2, 0.0, b - 32.0));
  col += PINK * dropHit * 0.4;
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
