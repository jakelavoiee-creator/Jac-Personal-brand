// count: 120000
// 12 / BLG GENESIS: particle pass. One vertex = one particle, placed in closed form from (id, uPhase):
// no simulation state, so every frame is exact and the loop is seamless.
// 85% of particles own a home pixel inside the letters (rejection-sampled from uText); 15% are free dust forever.

out vec4 vCol;

const vec3 BLUE  = vec3(0.04, 0.17, 1.0);
const vec3 CYAN  = vec3(0.25, 0.85, 1.0);
const vec3 VIOL  = vec3(0.48, 0.24, 1.0);
const vec3 HOT   = vec3(0.92, 0.96, 1.0);
const vec3 AMBER = vec3(1.0, 0.48, 0.10);

float formation(float ph) {
  float conv = smoothstep(0.24, 0.5, ph);
  conv = conv * conv * conv;
  return conv * (1.0 - smoothstep(0.75, 0.99, ph));
}
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
vec3 hypno(float k) {
  float h = fract(k);
  vec3 c = mix(BLUE, VIOL, smoothstep(0.0, 0.33, h));
  c = mix(c, CYAN, smoothstep(0.33, 0.66, h));
  return mix(c, BLUE, smoothstep(0.66, 1.0, h));
}

void main() {
  float id = float(gl_VertexID);
  float asp = uRes.x / uRes.y;
  float h1 = hash12(vec2(id, 0.13)), h2 = hash12(vec2(id, 0.71)), h3 = hash12(vec2(id, 0.37)), h4 = hash12(vec2(id, 0.93));

  // ---- home inside BLG ----
  vec2 home = vec2(-1.0);
  if (h4 > 0.15) {
    for (int k = 0; k < 14; k++) {
      vec2 c = vec2(hash12(vec2(id, float(k) * 1.31 + 5.0)), hash12(vec2(id, float(k) * 2.17 + 9.0)));
      c = 0.5 + (c - 0.5) * vec2(0.82, 0.46);       // search the wordmark's bounding area
      if (textureLod(uText, c, 0.0).r > 0.5) { home = c; break; }
    }
  }
  bool isText = home.x >= 0.0;

  // ---- free state: loop-periodic orbit around a random anchor + a shared slow current ----
  vec2 anchor = vec2(h1, h2) * 1.3 - 0.15;
  float k1 = 1.0 + floor(h3 * 3.0), k2 = 1.0 + floor(h4 * 3.0);
  vec2 orbit = vec2(cos(cyc(k1) + h1 * TAU), sin(cyc(k2) + h2 * TAU)) * (0.03 + 0.1 * h3);
  vec2 cur = vec2(sin(cyc(1.0) + anchor.y * 5.0), cos(cyc(1.0) + anchor.x * 4.0)) * 0.05;
  vec2 freeP = anchor + orbit / vec2(asp, 1.0) + cur;

  // ---- convergence: staggered arrival on a spiral path ----
  float f = formation(uPhase);
  float e = 0.0;
  vec2 pos = freeP;
  if (isText) {
    float delay = h3 * 0.4;
    e = clamp((f - delay) / (1.0 - delay), 0.0, 1.0);
    e = e * e * (3.0 - 2.0 * e);
    vec2 d = (freeP - home) * vec2(asp, 1.0);
    float th = e * (2.0 + 3.0 * h1) * (h2 > 0.5 ? 1.0 : -1.0);
    pos = home + (rot(th) * d * (1.0 - e)) / vec2(asp, 1.0);
    pos += vec2(sin(cyc(16.0) + h1 * TAU), cos(cyc(16.0) + h2 * TAU)) * 0.0007 * e;   // locked shimmer
  }

  // ---- look ----
  float px = uRes.y / 1080.0;
  float size = (1.4 + 2.6 * h2) * px;
  bool orb = h3 > 0.985 && !isText;                   // rare big bokeh orbs (ref 04)
  if (orb) size *= 5.0;
  vec3 col = hypno(h1 * 0.35 + uPhase + home.x * 0.4);
  if (h2 > 0.93) col = AMBER;                          // ~7% amber
  col = mix(col, HOT, e * e * 0.6);                    // white-hot when locked
  if (orb) col = mix(col, HOT, 0.5);
  float bright = isText ? (0.30 + 0.25 * h1) * (1.0 + 0.6 * (1.0 - e)) : (orb ? 0.35 : 0.22);

  vCol = vec4(col, bright);
  gl_Position = vec4(pos * 2.0 - 1.0, 0.0, 1.0);
  gl_PointSize = size;
}
