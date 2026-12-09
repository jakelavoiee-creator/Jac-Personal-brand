// 28 / AURA ECHO: a black profile head; behind it, its double made of light tears, glitches, burns and drifts   (energy 5→10→6)
// North star: ref "DKxdxGEt4db". A dark human silhouette, still and calm; its aura is the chaos. The light-double cuts
//             between treatments on the bar (then every 2 beats in the build, every beat in the peak): slit-scan tear,
//             hologram scanlines, lightning contour, bloom fog. Colour cycles violet → cobalt → teal → pink.
// Zones:   [void: black]  [head: raymarched bust in profile, black matte, rim lit by its own aura]
//          [echo: 2D profile-slice SDF, offset left + larger, the mode carousel]  [floor: glitter dust]
// Story:   1-4 BREATHE (bar cuts, soft) · 5-8 BUILD (2-beat cuts, tears grow, quake) · 9 DROP (echo detonates white)
//          9-12 PEAK (beat cuts, strobe ≤2/s) · 13-16 DRIFT (fog + dust, cuts slow back to bars)
// Palette: black · violet · cobalt · teal · pink · blue-white

#ifndef TAPS
#define TAPS 2
#endif
#ifndef STEPS
#define STEPS 64
#endif
const vec3 INK  = vec3(0.003, 0.004, 0.02);
const vec3 BWHT = vec3(0.86, 0.92, 1.00);

float kick(float bp, float rel) { return (1.0 - exp(-bp * 40.0)) * exp(-bp * rel); }
float smin(float a, float b, float k) { float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0); return mix(b, a, h) - k * h * (1.0 - h); }
float smax(float a, float b, float k) { return -smin(-a, -b, k); }
float sdEll(vec3 p, vec3 r) { float k0 = length(p / r), k1 = length(p / (r * r)); return k0 * (k0 - 1.0) / k1; }
float sdCap(vec3 p, vec3 a, vec3 b, float r) { vec3 pa = p - a, ba = b - a; float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0); return length(pa - ba * h) - r; }

// ---- the bust: head ~1 unit tall, facing +z, y up ----
float bust(vec3 p) {
  vec3 q = p; q.x = abs(q.x);
  float d = sdEll(p - vec3(0.0, 0.16, -0.06), vec3(0.34, 0.40, 0.44));               // cranium
  d = smin(d, sdEll(p - vec3(0.0, -0.10, 0.08), vec3(0.27, 0.32, 0.30)), 0.12);       // face mass
  d = smin(d, sdEll(p - vec3(0.0, -0.34, 0.17), vec3(0.12, 0.085, 0.11)), 0.08);      // chin
  d = smin(d, sdEll(q - vec3(0.15, -0.24, 0.10), vec3(0.10, 0.08, 0.14)), 0.09);      // jaw
  d = smin(d, sdEll(q - vec3(0.13, -0.02, 0.24), vec3(0.09, 0.06, 0.08)), 0.06);      // cheekbones
  d = smin(d, sdEll(p - vec3(0.0, 0.09, 0.27), vec3(0.23, 0.05, 0.08)), 0.06);        // brow ridge
  d = smax(d, -sdEll(q - vec3(0.115, 0.015, 0.36), vec3(0.075, 0.045, 0.06)), 0.04);  // eye sockets
  d = smin(d, sdEll(q - vec3(0.115, 0.015, 0.31), vec3(0.05, 0.032, 0.04)), 0.02);    // closed lids
  d = smin(d, sdCap(p, vec3(0.0, 0.05, 0.33), vec3(0.0, -0.10, 0.43), 0.032), 0.05);  // nose bridge
  d = smin(d, sdEll(p - vec3(0.0, -0.11, 0.42), vec3(0.05, 0.035, 0.04)), 0.03);      // nose tip
  d = smin(d, sdEll(p - vec3(0.0, -0.195, 0.355), vec3(0.085, 0.022, 0.04)), 0.025);  // upper lip
  d = smin(d, sdEll(p - vec3(0.0, -0.245, 0.345), vec3(0.075, 0.026, 0.04)), 0.025);  // lower lip
  d = smin(d, sdEll(q - vec3(0.335, 0.0, -0.03), vec3(0.04, 0.10, 0.065)), 0.04);     // ears
  d = smin(d, sdCap(p, vec3(0.0, -0.30, -0.06), vec3(0.0, -0.85, -0.04), 0.155), 0.14); // neck
  d = smin(d, sdEll(p - vec3(0.0, -1.06, -0.06), vec3(0.78, 0.26, 0.30)), 0.22);      // shoulders
  return d;
}

vec3 bustN(vec3 p) {
  vec2 e = vec2(0.0015, 0.0);
  return normalize(vec3(bust(p + e.xyy) - bust(p - e.xyy), bust(p + e.yxy) - bust(p - e.yxy), bust(p + e.yyx) - bust(p - e.yyx)));
}

vec3 pal(float t) {
  t = fract(t) * 4.0;
  vec3 a = vec3(0.58, 0.30, 1.00), b = vec3(0.14, 0.30, 1.00), c = vec3(0.15, 0.95, 0.80), d = vec3(1.00, 0.35, 0.85);
  return t < 1.0 ? mix(a, b, t) : t < 2.0 ? mix(b, c, t - 1.0) : t < 3.0 ? mix(c, d, t - 2.0) : mix(d, a, t - 3.0);
}

const float DIST = 3.0, FOC = 1.9;
const vec2 HEADX = vec2(0.26, 0.0);          // head sits on the right third
const vec3 TA = vec3(0.0, -0.18, 0.02);

// profile slice of the bust (side view): world (z,y) from screen q
float echoD(vec2 q, vec2 off, float sc) {
  vec2 w = (q - HEADX - off) / sc * (DIST / FOC);
  return bust(vec3(0.0, w.y + TA.y, w.x + TA.z)) * sc * (FOC / DIST);   // back to screen units
}

vec3 render(vec2 uv0, float b) {
  float asp = uRes.x / uRes.y;
  float bp = fract(b);
  float build = smoothstep(16.0, 32.0, b) * step(b, 32.0);
  float peak = step(32.0, b) * step(b, 48.0);
  float dropHit = step(32.0, b) * exp(-(b - 32.0) * 1.1);
  float drift = smoothstep(48.0, 52.0, b);
  float qa = kick(bp, 5.0) * (build * 1.0 + dropHit * 1.6 + peak * 0.35) + build * build * 0.4;
  vec2 shake = vec2(sin(TAU * b * 3.0) * 0.6 + sin(TAU * b * 7.0 + 1.3) * 0.4,
                    sin(TAU * b * 5.0 + 0.7) * 0.6 + sin(TAU * b * 11.0 + 2.1) * 0.4) * 0.006 * qa;
  vec2 q = (uv0 - 0.5 + shake) * vec2(asp, 1.0);

  // ---- cut grid: bars → 2 beats (build) → beats (peak) → bars (drift) ----
  float segLen = b < 16.0 ? 4.0 : b < 32.0 ? 2.0 : b < 48.0 ? 1.0 : 4.0;
  float seg = floor(b / segLen) + (b < 16.0 ? 0.0 : b < 32.0 ? 100.0 : b < 48.0 ? 200.0 : 300.0);
  float h = hash12(vec2(seg, 4.7));
  int mode = int(floor(h * 4.0));
  if (b >= 48.0) mode = 3;                                       // drift = fog
  vec3 C = pal(seg * 0.27 + 0.05 * b);
  vec3 C2 = pal(seg * 0.27 + 0.05 * b + 0.3);

  // echo placement: left of the head, a touch bigger; breathes on the kick
  float sc = 1.06 + 0.03 * kick(bp, 4.0) + 0.08 * dropHit;
  vec2 off = vec2(-0.62 - 0.04 * sin(cyc(2.0)), 0.015);
  float rows = 140.0;
  float row = floor(uv0.y * rows);
  float lineP = fract(uv0.y * rows);
  float gAmt = 0.4 + 0.6 * build + 0.8 * peak + 1.5 * dropHit;

  vec3 echo = vec3(0.0);
  float dE = echoD(q, off, sc);
  float fill = smoothstep(0.004, -0.004, dE);
  float energy = 0.55 + 0.5 * kick(bp, 3.0) * (0.4 + build + peak) + 1.4 * dropHit;

  if (mode == 0) {
    // SLIT-SCAN TEAR: rows torn sideways, smeared to the left
    float tr = hash12(vec2(row, floor(b * 4.0)));
    float o = (tr > 0.55 ? (hash12(vec2(row * 1.7, floor(b * 4.0))) - 0.3) * 0.25 * gAmt : 0.0);
    float acc = 0.0;
    for (int k = 0; k < 6; k++) {
      float fk = float(k);
      float dk = echoD(q + vec2(o + fk * 0.035 * (0.5 + gAmt), 0.0), off, sc);
      acc += smoothstep(0.004, -0.004, dk) * exp(-fk * 0.45);
    }
    echo = mix(C, BWHT, 0.35) * acc * 0.55 * (0.7 + 0.3 * step(0.25, lineP));
  } else if (mode == 1) {
    // HOLOGRAM: scanline fill, jitter, bright contour
    float jit = (hash12(vec2(row, floor(b * 8.0))) - 0.5) * 0.012 * gAmt;
    float dj = echoD(q + vec2(jit, 0.0), off, sc);
    float f = smoothstep(0.004, -0.004, dj);
    float scan = 0.45 + 0.55 * smoothstep(0.2, 0.5, lineP) * smoothstep(0.9, 0.6, lineP);
    float band = smoothstep(0.08, 0.0, abs(fract(uv0.y * 1.5 - b * 0.5) - 0.5) - 0.3);
    echo = mix(C, C2, uv0.y) * f * scan * (0.55 + 0.6 * band) + BWHT * exp(-abs(dj) * 400.0) * 0.8;
  } else if (mode == 2) {
    // LIGHTNING CONTOUR: displaced contour, white-hot core, coloured halo, a second ghost line
    float n = pnoise(vec3(q * 9.0, floor(b * 4.0) * 3.1), vec3(64.0, 64.0, 1e4)) - 0.5;
    float n2 = pnoise(vec3(q * 22.0 + 5.0, floor(b * 8.0) * 1.7), vec3(64.0, 64.0, 1e4)) - 0.5;
    float dl = dE + n * 0.035 * (0.6 + gAmt) + n2 * 0.01;
    float dl2 = echoD(q + vec2(0.06, 0.0), off, sc) + n * 0.05;
    echo = BWHT * exp(-abs(dl) * 700.0) * 1.4 + C * exp(-abs(dl) * 60.0) * 0.7 + C2 * exp(-abs(dl2) * 300.0) * 0.5;
    echo += C * fill * 0.08;
  } else {
    // BLOOM FOG: the double as a soft luminous cloud, brighter face edge, dust inside
    float soft = smoothstep(0.12, -0.10, dE + (loopFbm(q * 3.0, vec2(8.0), vec2(0.0, 1.0), 4.0, 3) - 0.5) * 0.12);
    float edgeF = exp(-abs(dE) * 40.0);
    echo = mix(C, BWHT, 0.25) * (soft * 0.7 + edgeF * 0.5);
    float dots = step(0.93, hash12(floor(gl_FragCoord.xy / 2.0) + floor(b * 2.0)));
    echo += BWHT * dots * soft * 0.6;
  }
  echo *= energy;

  // ---- void + floor dust ----
  vec3 col = INK + C * 0.05 * exp(-length(q - HEADX - off) * 2.0);
  vec2 cell = floor(gl_FragCoord.xy / (uRes.y / 260.0));
  float sp = hash12(cell);
  float tw = 0.5 + 0.5 * sin(TAU * (sp * 7.0 + b * (0.5 + floor(sp * 3.0) * 0.5)));
  float floorM = smoothstep(-0.15, -0.5, q.y) * smoothstep(-0.2 - asp * 0.5, 0.2, q.x - 0.25 * q.y);
  col += mix(C, C2, sp) * step(0.965, sp) * tw * floorM * (0.6 + energy * 0.5);

  // ---- the head (raymarched profile, black matte, aura rim) ----
  vec3 ro = TA + vec3(-DIST, 0.0, 0.0);
  vec3 rd = normalize(vec3(FOC, (q - HEADX).y, (q - HEADX).x));
  float t = 0.0, hit = 0.0, dmin = 1e3;
  for (int i = 0; i < STEPS; i++) {
    float d = bust(ro + rd * t);
    dmin = min(dmin, d);
    if (d < 0.001) { hit = 1.0; break; }
    t += d * 0.95;
    if (t > 4.5) break;
  }
  if (hit > 0.5) {
    vec3 p = ro + rd * t;
    vec3 n = bustN(p);
    vec3 L = normalize(vec3(0.15, 0.25, -1.0));                  // the aura lights it from behind (−z = left)
    float rim = pow(1.0 - max(dot(n, -rd), 0.0), 2.5) * max(dot(n, L), 0.0);
    float key = max(dot(n, normalize(vec3(-0.8, 0.5, 0.3))), 0.0);
    vec3 head = vec3(0.012, 0.014, 0.03) + vec3(0.05, 0.06, 0.1) * key * key * 0.22;
    head += mix(C, BWHT, 0.3) * rim * (0.3 + 0.7 * energy);
    head += BWHT * pow(rim, 3.0) * 0.4 * energy;
    float rimF = pow(1.0 - max(dot(n, -rd), 0.0), 3.0) * max(dot(n, normalize(vec3(-0.2, 0.3, 1.0))), 0.0);
    head += mix(C2, BWHT, 0.4) * rimF * 0.35;                    // faint front rim: the face reads
    col = head;                                                   // the head occludes its aura
  } else {
    col += echo;
    col += C * exp(-dmin * 30.0) * 0.06 * energy;
  }

  // drop: echo detonates (white burst through the double) + peak strobe
  col += BWHT * dropHit * smoothstep(0.25, -0.2, dE) * (1.0 - hit) * 1.2;
  float strobe = peak * step(mod(floor(b), 2.0), 0.5) * exp(-bp * 14.0) * (1.0 - smoothstep(44.0, 48.0, b));
  col += mix(C, BWHT, 0.5) * strobe * 0.25;
  col = mix(col, BWHT * 2.2, step(32.0, b) * smoothstep(0.1, 0.0, b - 32.0));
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
  col = aces(col * 1.1);
  col *= mix(0.2, 1.0, vignette(uv0 - 0.5, 0.3, 0.95));
  col = crushBlacks(col, 0.012);
  fragColor = vec4(grain(col, 0.04), 1.0);
}
