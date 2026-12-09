// count: 600000
// 15 / BLG SANDSTORM: particle pass. 200k grains × 3 trail taps (motion streaks). Closed form → seamless.
// Timeline: bars 1-4 STORM · 5-8 SETTLE (bottom-up, like a dune building) · 9-12 SCULPTURE · 13-16 EROSION (left → right gust)

out vec4 vCol;

// tension palette: burgundy → blood red → hot pink → soft pink, electric-blue rim light
const vec3 UMBER = vec3(0.29, 0.016, 0.094);   // burgundy #4A0418
const vec3 SAND  = vec3(0.88, 0.06, 0.18);     // blood red #E0102F
const vec3 GOLD  = vec3(1.0, 0.18, 0.53);      // hot pink #FF2E88
const vec3 HOTW  = vec3(1.0, 0.62, 0.78);      // soft pink #FF9EC8
const vec3 EBLUE = vec3(0.12, 0.24, 1.0);      // electric blue #1E3CFF

// per-grain settle (0 = free, 1 = home). Periodic: 0 at phase 0 and 1.
float settle(float ph, vec2 home, float h) {
  float tIn  = 0.25 + 0.2 * home.y + 0.04 * h;              // bottom of the letters lands first (bars 5-8)
  float tOut = 0.76 + 0.2 * home.x + 0.02 * h;              // gust erodes left → right (bars 13-16)
  float a = smoothstep(tIn, tIn + 0.07, ph);
  float b = smoothstep(tOut, tOut + 0.035, ph);
  return a * (1.0 - b);
}

vec2 stormPos(float ph, float h1, float h2, float h3) {
  float K = 5.0 + floor(h3 * 6.0);                           // 5-10 screen-widths per loop (whole numbers)
  float x = fract(h1 + ph * K + 0.03 * sin(cyc(3.0) + h2 * 20.0)) * 1.3 - 0.15;
  float y = h2 * 1.2 - 0.1
          + 0.06 * sin(x * 7.0 + cyc(2.0) + h1 * 6.0)       // gust waves riding through the stream
          + 0.025 * sin(x * 23.0 - cyc(5.0) + h3 * 9.0);
  return vec2(x, y);
}

void main() {
  float id = float(gl_VertexID);
  float pid = floor(id / 3.0), tap = mod(id, 3.0);
  float h1 = hash12(vec2(pid, 0.13)), h2 = hash12(vec2(pid, 0.71)), h3 = hash12(vec2(pid, 0.37)), h4 = hash12(vec2(pid, 0.93));

  vec2 home = vec2(-1.0);
  if (h4 > 0.2) {
    for (int k = 0; k < 14; k++) {
      vec2 c = vec2(hash12(vec2(pid, float(k) * 1.31 + 5.0)), hash12(vec2(pid, float(k) * 2.17 + 9.0)));
      c = 0.5 + (c - 0.5) * vec2(0.82, 0.46);
      if (textureLod(uText, c, 0.0).r > 0.5) { home = c; break; }
    }
  }
  bool isText = home.x >= 0.0;

  float ph = uPhase - tap * 0.0065;                          // trail taps sample the recent past
  vec2 free = stormPos(fract(ph), h1, h2, h3);
  float e = isText ? settle(fract(ph), home, h1) : 0.0;
  e = e * e * (3.0 - 2.0 * e);
  // arc in from the stream (falls slightly from above while settling, like sand landing)
  vec2 pos = mix(free, home, e) + vec2(0.0, 0.08 * e * (1.0 - e));
  pos += (vec2(h1, h2) - 0.5) * 0.0015 * e * kickEnv(6.0);   // grains jump on the kick while sculpted

  // sculpture lighting: normal from the blurred letter mask, light sweeps across once per 4 bars
  vec3 col = mix(UMBER, SAND, h1);
  col = mix(col, GOLD, step(0.85, h2));
  if (isText) {
    float lod = 3.0;
    vec2 dx = vec2(0.004, 0.0), dy = vec2(0.0, 0.007);
    vec2 g = vec2(textureLod(uText, home + dx, lod).r - textureLod(uText, home - dx, lod).r,
                  textureLod(uText, home + dy, lod).r - textureLod(uText, home - dy, lod).r);
    vec3 n = normalize(vec3(-g * 2.5, 0.6));
    vec3 L = normalize(vec3(cos(cyc(4.0)) * 0.8, 0.5 + 0.3 * sin(cyc(4.0)), 0.6));
    float lit = clamp(dot(n, L), 0.0, 1.0);
    float rim = pow(1.0 - n.z, 2.0) * 1.5;
    col = mix(col, mix(UMBER * 0.6, HOTW, lit) + EBLUE * rim * 1.4 + GOLD * rim * lit, e);   // blue rim = the charge
  }

  float trailFade = tap == 0.0 ? 1.0 : (tap == 1.0 ? 0.45 : 0.2);
  float speedBright = 0.6 + 0.4 * (1.0 - e);
  float bright = (isText ? 0.36 + 0.55 * e : 0.36) * trailFade * speedBright * (0.6 + 0.8 * h3);
  float px = uRes.y / 1080.0;
  vCol = vec4(col, bright);
  gl_Position = vec4(pos * 2.0 - 1.0, 0.0, 1.0);
  gl_PointSize = (1.6 + 2.4 * h2) * px * (1.0 + 0.25 * e);
}
