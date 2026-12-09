// count: 600000
// 19 / BLG SAND FALL: particle pass. 200k grains × 3 trail taps. Closed form in uBeat → seamless.
// A sheet of sand rains from the ceiling over every column; each grain falls under gravity and lands in its home inside the letters. Lands bottom-up (hourglass). Drains through the floor in bars 13-16.

out vec4 vCol;

const vec3 BURG = vec3(0.29, 0.016, 0.094);
const vec3 RED  = vec3(0.88, 0.06, 0.18);
const vec3 PINK = vec3(1.0, 0.18, 0.53);
const vec3 SOFT = vec3(1.0, 0.62, 0.78);
const vec3 BLUE = vec3(0.12, 0.24, 1.0);
const vec3 WHITE = vec3(1.0, 0.95, 0.97);

const float TOP = 1.03;       // nozzle height (uv)
const float G = 1.1;          // gravity, uv per beat²

// nozzle n sweeps x = 0.5 + 0.43 sin(2π (b/4 + φn)): one sweep each way per bar
float nozzleX(float b, float n) { return 0.5 + 0.43 * sin(TAU * (b / 8.0 + n / 3.0)); }

// first time ≥ t0 when nozzle n is over x
float departTime(float x, float n, float t0) {
  float s = clamp((x - 0.5) / 0.43, -0.999, 0.999);
  float a0 = asin(s) / TAU, a1 = 0.5 - asin(s) / TAU;       // the two crossings per cycle (in cycles)
  float best = 1e9;
  for (int k = 0; k < 2; k++) {
    float a = k == 0 ? a0 : a1;
    float tb = (a - n / 3.0) * 8.0;                          // b at that crossing in some cycle
    tb += 8.0 * ceil((t0 - tb) / 8.0);                       // first one at or after t0
    best = min(best, tb);
  }
  return best;
}

void main() {
  float id = float(gl_VertexID);
  float pid = floor(id / 3.0), tap = mod(id, 3.0);
  float h1 = hash12(vec2(pid, 0.13)), h2 = hash12(vec2(pid, 0.71)), h3 = hash12(vec2(pid, 0.37)), h4 = hash12(vec2(pid, 0.93));
  float b = uBeat - tap * 0.05;                             // trail taps: the recent past
  b = mod(b, uBeats);

  vec2 home = vec2(-1.0);
  for (int k = 0; k < 14; k++) {
    vec2 c = vec2(hash12(vec2(pid, float(k) * 1.31 + 5.0)), hash12(vec2(pid, float(k) * 2.17 + 9.0)));
    c = 0.5 + (c - 0.5) * vec2(0.82, 0.46);
    if (textureLod(uText, c, 0.0).r > 0.5) { home = c; break; }
  }
  float px = uRes.y / 1080.0;
  bool dust = home.x < 0.0 || h4 < 0.12;
  if (dust) {
    // floating dust in the spotlight cone: slow orbits, whole cycles per loop
    vec2 p = vec2(h1, h2) + 0.03 * vec2(sin(TAU * (b / 32.0 + h3)), cos(TAU * (b / 16.0 + h1)));
    p.y = fract(p.y + b / 64.0 * (1.0 + floor(h3 * 2.0)));
    float cone = exp(-abs(p.x - 0.5) * 3.0 / (0.3 + (1.0 - p.y)));
    vCol = vec4(mix(SOFT, WHITE, 0.5), 0.06 * cone * (tap == 0.0 ? 1.0 : 0.0));
    gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
    gl_PointSize = (1.0 + 1.5 * h2) * px;
    return;
  }

  // ---- arrival: bottom of the letters first (hourglass), all landed before the drop ----
  float yn = clamp((home.y - 0.27) / 0.46, 0.0, 1.0);
  float n = floor(h3 * 3.0);                                  // which nozzle
  float fallT = sqrt(2.0 * (TOP - home.y) / G);              // beats to fall
  float tWant = 2.5 + 26.0 * yn + 2.0 * h1;                  // when this layer should land
  float tDep = tWant - fallT;                               // a sheet of sand rains straight down over every column
  float tLand = tDep + fallT;
  // drain: floor opens, bottom grains fall first
  float tRel = 49.0 + 10.0 * yn + 1.5 * h2;

  vec2 pos; float vis = 1.0; float speed = 0.0; float land = 0.0;
  if (b < tDep) { vis = 0.0; pos = vec2(nozzleX(b, n), TOP); }
  else if (b < tLand) {
    float t = b - tDep;
    pos = vec2(home.x + (h2 - 0.5) * 0.003 * (1.0 - t / fallT) + 0.002 * sin(t * 9.0 + h1 * 30.0), TOP - 0.5 * G * t * t);
    speed = G * t;
  } else if (b < tRel) {
    float t = b - tLand;
    pos = home + vec2(0.0, 0.012 * exp(-t * 7.0) * abs(sin(t * 18.0)));   // bounce and settle
    land = exp(-t * 5.0);
    // peak: grains jump on every kick
    float peak = step(32.0, b) * step(b, 48.0);
    pos += (vec2(h1, h2) - 0.5) * 0.004 * peak * exp(-fract(b) * 6.0);
  } else {
    float t = b - tRel;
    pos = home - vec2((h1 - 0.5) * 0.02 * t, 0.5 * 2.4 * 0.6 * t * t);
    speed = 2.4 * 0.6 * t;
    vis = step(-0.05, pos.y);
  }

  // ---- colour: tension sand, lit by a spotlight from above ----
  vec3 col = mix(BURG, RED, h1);
  col = mix(col, PINK, step(0.82, h2));
  col = mix(col, SOFT, step(0.97, h2));
  float lit = 0.55 + 0.45 * smoothstep(0.2, 0.8, pos.y);
  col *= lit;
  col = mix(col, mix(PINK, SOFT, 0.5), step(0.001, speed) * (1.0 - step(tRel, b)) * 0.5);   // grains in the light beam glow
  col += WHITE * land * 0.8;                                  // impact sparkle
  col += BLUE * 0.25 * step(0.9, h3) * (1.0 - smoothstep(0.0, 0.3, speed));   // rare blue grains = the charge
  float trailFade = tap == 0.0 ? 1.0 : (tap == 1.0 ? 0.45 : 0.2);
  float falling = step(0.001, speed) * (1.0 - step(tRel, b));
  float bright = (0.42 + 0.35 * min(speed, 1.5) + 1.2 * falling) * trailFade * vis * (0.6 + 0.8 * h3);
  vCol = vec4(col, bright);
  gl_Position = vec4(pos * 2.0 - 1.0, 0.0, 1.0);
  gl_PointSize = (1.5 + 2.2 * h2) * px * (1.0 + 0.3 * land + 0.7 * falling);
}
