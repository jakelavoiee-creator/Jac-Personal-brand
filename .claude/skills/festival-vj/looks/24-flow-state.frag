// 24 / FLOW STATE: euphoric long-exposure light ribbons riding a living current   (energy 5→10→7)   no text
// North star: the feeling when the music carries you. Thousands of silky light ribbons trace a breathing flow field like a
//             long-exposure photo of the dance floor's energy. Pulse on kicks, the current tightens and accelerates on the build,
//             the drop flips it into a radial bloom from the centre, the peak strobes hue per bar.
// Zones:   [void: black]  [ribbons: streamline integration of an analytic flow, hashed bright lanes]
//          [heat: tension palette along each lane]  [light: core bloom, drop burst, kick shimmer]
// Story:   1-4 DRIFT · 5-8 ACCELERATE (field tightens, quake) · 9 BLOOM (radial burst) · 9-12 EUPHORIA · 13-16 SETTLE → seam
// Palette: black · burgundy · blood red · hot pink · soft pink · electric blue · white-hot

#ifndef TAPS
#define TAPS 2
#endif
const vec3 WHITE = vec3(1.0, 0.95, 0.97);
const vec3 RED   = vec3(0.88, 0.06, 0.18);
const vec3 PINK  = vec3(1.0, 0.18, 0.53);
const vec3 SOFT  = vec3(1.0, 0.62, 0.78);
const vec3 BLUE  = vec3(0.12, 0.24, 1.0);
const vec3 BURG  = vec3(0.29, 0.016, 0.094);

float kick(float bp, float rel) { return (1.0 - exp(-bp * 40.0)) * exp(-bp * rel); }

float gB, gBuild, gPeak, gDrop, gRadial;
// analytic swirling field: sum of rotated sine waves (cheap, smooth, loop-safe in b)
vec2 field(vec2 p) {
  float t = TAU * gB / 64.0;
  vec2 v = vec2(0.0);
  v += vec2(sin(p.y * 2.1 + t * 2.0), cos(p.x * 1.7 - t * 3.0));
  v += 0.6 * vec2(sin(p.y * 4.3 - p.x * 1.1 + t * 4.0), cos(p.x * 3.9 + p.y * 0.7 - t * 2.0));
  v += 0.3 * vec2(sin(p.y * 8.7 + t * 6.0), cos(p.x * 9.1 - t * 5.0));
  v = normalize(v + vec2(0.6, 0.0) * (1.0 + gBuild * 2.0));               // a prevailing current that strengthens on the build
  vec2 rad = normalize(p + 1e-4);
  return normalize(mix(v, rad, gRadial));
}

vec3 render(vec2 uv0, float b) {
  float asp = uRes.x / uRes.y;
  float bp = fract(b);
  gB = b;
  gBuild = smoothstep(16.0, 32.0, b) * step(b, 32.0);
  gPeak = step(32.0, b) * step(b, 48.0);
  gDrop = step(32.0, b) * exp(-(b - 32.0) * 1.0);
  gRadial = gDrop * 0.85;

  float qa = kick(bp, 5.0) * (gBuild * 1.2 + gDrop * 1.5 + gPeak * 0.4) + gBuild * gBuild * 0.3;
  vec2 shake = vec2(sin(TAU * b * 3.0) * 0.6 + sin(TAU * b * 7.0 + 1.3) * 0.4,
                    sin(TAU * b * 5.0 + 0.7) * 0.6 + sin(TAU * b * 11.0 + 2.1) * 0.4) * 0.008 * qa;
  vec2 q = (uv0 - 0.5 + shake) * vec2(asp, 1.0) * (1.0 - 0.02 * kick(bp, 4.0));

  // integrate the streamline through this pixel both ways; lanes = hashed bands of the "stream function" carried along it
  vec2 p = q * 1.6;
  float h = 0.02;
  vec2 a = p, c = p;
  for (int i = 0; i < 14; i++) { a -= field(a) * h; c += field(c) * h; }
  // a lane id that is constant along a streamline: perpendicular coordinate at both ends, averaged
  vec2 n0 = field(p);
  float lane = dot(a + c, vec2(-n0.y, n0.x)) * 0.5 * 16.0;
  float li = floor(lane), lf = fract(lane);
  float hl = hash12(vec2(li, 3.0));
  float on = step(0.35, hl);
  float width = 0.12 + 0.25 * hash12(vec2(li, 5.0));
  float dl = abs(lf - 0.5);
  float rib = (smoothstep(width, 0.0, dl) + 0.5 * exp(-dl * 6.0)) * on;   // silky ribbon + glow
  // light pulses travelling along each lane (whole cycles per loop)
  float along = dot(p, n0) * 6.0 - TAU * b * (0.5 + floor(hl * 3.0) * 0.5) / 1.0;
  float pulse = 0.55 + 0.45 * sin(along + hl * 20.0);

  // tension heat along the lane; the peak rotates the palette per bar
  float ph = fract(hl * 3.0 + b / 16.0 * gPeak);
  vec3 c0 = ph < 0.33 ? mix(PINK, RED, ph * 3.0) : ph < 0.66 ? mix(RED, BLUE, ph * 3.0 - 1.0) : mix(BLUE, SOFT, ph * 3.0 - 2.0);
  vec3 col = c0 * rib * pulse * (0.7 + 0.5 * kick(bp, 4.0)) * 1.2;
  col += WHITE * smoothstep(width * 0.3, 0.0, abs(lf - 0.5)) * on * pulse * 0.6;   // hot core of each ribbon

  // core bloom + drop burst
  float r = length(q);
  col += mix(PINK, WHITE, 0.4) * exp(-r * 4.0) * (0.08 + 0.6 * gDrop + 0.15 * gPeak * kick(bp, 4.0));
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
