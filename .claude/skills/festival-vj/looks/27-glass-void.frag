// 27 / GLASS VOID: a dark glass bust in a cobalt void; liquid light swims under its skin like marbled neon   (energy 4→10→5)
// North star: ref 12 (glassvoid). Intimate, hypnotic, expensive. One human form, black glass, lit from inside by
//             rivers of electric-blue light that marble across the skin. The camera breathes around the face.
// Zones:   [void: black + defocused cobalt bokeh orbs]  [bust: raymarched SDF head/neck/shoulders, black glass, fresnel rim]
//          [liquid light: 3D domain-warped contour marble on the surface, white-hot cores]  [halo: proximity glow]
// Story:   1-4 DARK (rim only, light seeps in on kicks) · 5-8 BUILD (marble spreads, contours race, quake)
//          9 DROP (whole face floods white-blue, overexposed profile) · 9-12 PEAK (kick floods, strobe ≤2/s)
//          13-16 FADE (light drains down into the shoulders, rim only)
// Palette: black · deep cobalt · electric blue · periwinkle · blue-white (monochrome, like the reference)

#ifndef TAPS
#define TAPS 2
#endif
#ifndef STEPS
#define STEPS 72
#endif
const vec3 INK   = vec3(0.004, 0.008, 0.04);
const vec3 COBAL = vec3(0.05, 0.10, 0.60);
const vec3 ELEC  = vec3(0.16, 0.32, 1.00);
const vec3 PERI  = vec3(0.50, 0.62, 1.00);
const vec3 BWHT  = vec3(0.86, 0.92, 1.00);

float kick(float bp, float rel) { return (1.0 - exp(-bp * 40.0)) * exp(-bp * rel); }
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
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

// loop-safe 3D fbm: z-ish axis is the loop (period P cells per loop)
float fbm3(vec3 x, float P) {
  float s = 0.0, a = 0.5;
  for (int o = 0; o < 4; o++) {
    s += a * pnoise(x, vec3(64.0, 64.0, P));
    x = x * 2.03 + vec3(17.1, 9.3, 0.0); P *= 2.0; a *= 0.5;
  }
  return s / 0.9375;
}

// liquid light: domain-warped marble, contour lines + pools.  t = loop phase cells
vec2 marble(vec3 p, float b, float speed) {
  float T = uPhase * 8.0;                                     // 8 cells of morph per loop → seamless
  vec3 x = p * 2.6 + vec3(0.0, 0.0, 0.0);
  vec3 w = vec3(fbm3(vec3(x.xy * 1.0 + 3.1, T), 8.0), fbm3(vec3(x.yz * 1.0 + 7.7, T + 2.0), 8.0), 0.0);
  float f = fbm3(vec3(x.xy + x.z * 0.7 + (w.xy - 0.5) * 2.2, T + 4.0), 8.0);
  float flow = f * 9.0 - b * speed;                            // contours race on beat
  float line = pow(1.0 - abs(fract(flow) - 0.5) * 2.0, 18.0);
  float pool = smoothstep(0.56, 0.72, f);
  return vec2(line, pool);
}

vec3 bokeh(vec2 q, float b) {
  vec3 c = vec3(0.0);
  for (int i = 0; i < 9; i++) {
    float fi = float(i);
    vec2 h = vec2(hash12(vec2(fi, 1.3)), hash12(vec2(fi, 7.9)));
    vec2 ctr = (h - 0.5) * vec2(1.9, 1.1) + 0.08 * vec2(sin(cyc(1.0 + mod(fi, 2.0)) + fi), cos(cyc(1.0) + fi * 1.7));
    float r = 0.07 + 0.16 * hash12(vec2(fi, 3.3));
    float dd = length(q - ctr);
    float disk = smoothstep(r, r * 0.82, dd) * (0.55 + 0.45 * smoothstep(r * 0.5, r, dd));   // brighter rim = lens bokeh
    c += mix(COBAL, ELEC, h.x) * disk * (0.10 + 0.12 * h.y);
  }
  return c;
}

vec3 render(vec2 uv0, float b) {
  float asp = uRes.x / uRes.y;
  float bp = fract(b);
  float build = smoothstep(16.0, 32.0, b) * step(b, 32.0);
  float peak = step(32.0, b) * step(b, 48.0);
  float dropHit = step(32.0, b) * exp(-(b - 32.0) * 0.9);
  float fade = smoothstep(46.0, 60.0, b);
  float intro = 1.0 - smoothstep(0.0, 16.0, b);

  // quake: fluid sines at whole-beat multiples
  float qa = kick(bp, 5.0) * (build * 1.0 + dropHit * 1.6 + peak * 0.3) + build * build * 0.4;
  vec2 shake = vec2(sin(TAU * b * 3.0) * 0.6 + sin(TAU * b * 7.0 + 1.3) * 0.4,
                    sin(TAU * b * 5.0 + 0.7) * 0.6 + sin(TAU * b * 11.0 + 2.1) * 0.4) * 0.006 * qa;
  vec2 q = (uv0 - 0.5 + shake) * vec2(asp, 1.0);

  // camera breathes: yaw sways between 3/4 and profile, slow push on the build, kick nudge
  float yaw = 0.55 + 0.55 * sin(cyc(1.0) - 0.6) + 0.12 * sin(cyc(4.0));
  float pitch = -0.06 + 0.05 * sin(cyc(2.0) + 1.0);
  float dist = 2.55 - 0.45 * smoothstep(8.0, 32.0, b) * step(b, 32.0) - 0.45 * peak * (1.0 - smoothstep(40.0, 48.0, b)) - 0.08 * kick(bp, 6.0) * (peak + build);
  dist = mix(dist, 2.55, smoothstep(48.0, 60.0, b) * 0.0) + 0.45 * fade * 0.0;
  vec3 ta = vec3(0.0, -0.12, 0.0);
  vec3 ro = ta + vec3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)) * dist;
  vec3 fw = normalize(ta - ro), rt = normalize(cross(fw, vec3(0.0, 1.0, 0.0))), up = cross(rt, fw);
  vec2 qs = q + vec2(-0.18 * asp * 0.35, 0.0);                  // bust sits right of centre (rule of thirds)
  vec3 rd = normalize(fw * 1.9 + rt * qs.x + up * qs.y);

  // ---- void + bokeh ----
  vec3 col = INK + bokeh(q, b) * (0.6 + 0.5 * kick(bp, 3.0) * (peak + build * 0.5) + 1.2 * dropHit);
  col += COBAL * 0.10 * exp(-length(q - vec2(0.25, 0.1)) * 2.2);

  // ---- march ----
  float t = 0.0, dmin = 1e3, hit = 0.0;
  for (int i = 0; i < STEPS; i++) {
    vec3 p = ro + rd * t;
    float d = bust(p);
    dmin = min(dmin, d);
    if (d < 0.0008) { hit = 1.0; break; }
    t += d * 0.9;
    if (t > 6.0) break;
  }

  // energy of the light inside the glass
  float E = 0.18 + 0.25 * intro * kick(bp, 3.0)
          + build * (0.35 + 0.5 * kick(bp, 4.0))
          + peak * (0.55 + 0.7 * kick(bp, 3.5))
          + dropHit * 2.2;
  E *= 1.0 - 0.75 * fade;
  float speed = 0.35 + 0.9 * build + 0.6 * peak;

  if (hit > 0.5) {
    vec3 p = ro + rd * t;
    vec3 n = bustN(p);
    float fres = pow(1.0 - max(dot(n, -rd), 0.0), 3.0);
    // black glass: env reflection (softbox top-left + cobalt floor bounce)
    vec3 r = reflect(rd, n);
    float soft = smoothstep(0.55, 0.95, dot(r, normalize(vec3(-0.5, 0.8, 0.4))));
    vec3 env = BWHT * soft * 0.9 + ELEC * 0.18 * smoothstep(0.0, -0.6, r.y) + COBAL * 0.08;
    vec3 surf = INK * 0.4 + env * (0.15 + 0.85 * fres);
    surf += PERI * pow(fres, 1.6) * 0.55;                           // cobalt rim

    // liquid light lives under the skin
    vec2 m = marble(p, b, speed);
    // reveal region: light seeps up from the chest during the intro, floods on the drop, drains down in the fade
    float reveal = smoothstep(-1.1 + 1.6 * clamp(b / 30.0, 0.0, 1.0) + 1.4 * step(32.0, b) - 1.9 * fade, -1.3 + 1.6 * clamp(b / 30.0, 0.0, 1.0) + 1.4 * step(32.0, b) - 1.9 * fade, p.y);
    reveal = max(reveal, 0.25);
    float facing = 0.55 + 0.45 * max(dot(n, -rd), 0.0);              // subsurface feel: brighter face-on
    vec3 glow = (ELEC * m.y * 0.8 + mix(PERI, BWHT, m.x) * m.x * 1.4) * facing;
    // dotted / halftone shimmer in the pools (like the ref's scanned skin)
    vec2 dg = fract(gl_FragCoord.xy / (uRes.y / 180.0)) - 0.5;
    glow += BWHT * m.y * smoothstep(0.32, 0.18, length(dg)) * 0.35 * (build + peak);
    col = surf + glow * E * reveal;
    // the drop: whole face floods white-blue (overexposed profile)
    col += mix(ELEC, BWHT, 0.6) * dropHit * (0.4 + 1.2 * facing) * 1.1;
  } else {
    // halo: proximity glow around the silhouette (cheap volumetric bloom)
    col += ELEC * exp(-dmin * 26.0) * (0.10 + 0.45 * E);
    col += PERI * exp(-dmin * 90.0) * 0.12 * (0.4 + E);
  }

  // strobe in the peak: soft blue-white pump on beats 1 & 3 of each bar (≤ 2 flashes/s)
  float strobe = peak * step(mod(floor(b), 2.0), 0.5) * exp(-bp * 14.0) * (1.0 - smoothstep(44.0, 48.0, b));
  col += BWHT * strobe * 0.35;
  col = mix(col, BWHT * 2.2, step(32.0, b) * smoothstep(0.12, 0.0, b - 32.0));    // drop flash frame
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
  col *= mix(0.15, 1.0, vignette(uv0 - 0.5, 0.25, 0.95));
  col = crushBlacks(col, 0.015);
  fragColor = vec4(grain(col, 0.05), 1.0);
}
