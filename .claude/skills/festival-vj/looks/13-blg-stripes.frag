// phrases: BLG
// 13 / BLG STRIPES: six-row ticker, rows alternate direction   (energy 6→9)
// North star: the wall becomes a giant split-flap of the name; every row marches on the kick, rows counter-rotate.
// Zones:   6 horizontal rows (each 1/6 of the height): row 1 → right, row 2 → left, … row 6 → left
//          [ticker: BLG repeated, cap height ≈ 78% of the row]  [row grid: 6 px black seams]  [flashes + quake]
// Timing:  bars 1-12  each row steps a quarter-word on every kick (snap ease), soft pulse
//          bars 13-16 BUILD: steps double to 8th notes, earthquake ramps, rows tear sideways
//          seam = the drop: full-wall flash. Every 4-bar phrase the colour scheme rotates.
// Palette: black #000 · electric blue #0A2CFF · laser white #FFF6E8 · violet #7A3CFF · amber #FF7A1A

const vec3 BLUE  = vec3(0.04, 0.17, 1.0);
const vec3 WHITE = vec3(1.0, 0.965, 0.91);
const vec3 VIOL  = vec3(0.48, 0.24, 1.0);
const vec3 AMBER = vec3(1.0, 0.48, 0.10);
const vec3 CYAN  = vec3(0.25, 0.85, 1.0);

float easeSnap(float x) { return 1.0 - pow(1.0 - x, 4.0); }

// ticker position in words: 12 words over bars 1-12 (quarter-word per beat), then 4 more on 8ths in bars 13-16.
// total = 16 words per loop → whole number → seamless.
float tickerPos(float beat) {
  if (beat < 48.0) return (floor(beat) + easeSnap(fract(beat))) * 0.25;
  float b8 = (beat - 48.0) * 2.0;
  return 12.0 + (floor(b8) + easeSnap(fract(b8))) * 0.125;
}

void main() {
  vec2 uv = gl_FragCoord.xy / uRes;
  float asp = uRes.x / uRes.y;
  float bp = beatPh();
  float build = step(48.0, uBeat) * smoothstep(48.0, 64.0, uBeat);       // 0 → 1 across bars 13-16
  float phraseIdx = floor(uBeat / 16.0);

  // ---- camera: soft pump before the build, earthquake during it ----
  float j = floor(uBeat * 32.0);
  float quake = exp(-bp * 5.0) * build * 1.4 + build * build * 0.4;
  vec2 shake = vec2(hash12(vec2(j, 1.0)) - 0.5, hash12(vec2(j, 2.0)) - 0.5) * 0.02 * quake;
  vec2 c = (uv - 0.5) * (1.0 - 0.02 * kickEnv(6.0) * (1.0 - build)) + 0.5 + shake;

  // ---- rows ----
  float rowF = (1.0 - c.y) * 6.0;                  // row 0 = top
  float row = floor(rowF);
  float ry = fract(rowF);                          // 0 top of row … 1 bottom
  float dir = mod(row, 2.0) < 0.5 ? 1.0 : -1.0;    // top row moves right, next left, …
  // tear: during the build, random rows get shoved on 16ths
  float s16 = floor(uBeat * 4.0);
  float tear = (hash12(vec2(row, s16)) - 0.5) * 0.25 * build * step(0.55, hash12(vec2(row, s16 + 3.0)));

  // ticker geometry: word cell = word ink width + gap, in units of row height
  const float K = 1.12;                            // one atlas band-height = 1.12 row heights (cap ≈ 78% of row)
  float w = uAtlasW[0] * 3.5556 * K;               // ink width of "BLG" in row heights
  float cell = w + 0.55;                           // gap between repeats
  float x = c.x * asp * 6.0;                       // horizontal position in row heights
  float pos = tickerPos(uBeat) * cell;
  float lx = mod(x - dir * pos + tear * 6.0 * asp + row * 0.37 * cell, cell);
  vec2 b = vec2((lx - cell * 0.5) / (3.5556 * K) + 0.5, 0.5 + (0.5 - ry) / K);
  float t = phrase(0, b, 0.0);

  // ---- colour schemes: rotate every 4-bar phrase; alternate rows invert ----
  vec3 bgA, fgA, bgB, fgB;
  if (phraseIdx < 0.5)      { bgA = vec3(0.0); fgA = WHITE; bgB = BLUE;  fgB = vec3(0.0); }
  else if (phraseIdx < 1.5) { bgA = vec3(0.0); fgA = BLUE;  bgB = WHITE; fgB = vec3(0.0); }
  else if (phraseIdx < 2.5) { bgA = VIOL;    fgA = vec3(0.0); bgB = vec3(0.0); fgB = CYAN; }
  else                      { bgA = vec3(0.0); fgA = AMBER; bgB = AMBER; fgB = vec3(0.0); }
  bool odd = mod(row, 2.0) > 0.5;
  vec3 bg = odd ? bgB : bgA, fg = odd ? fgB : fgA;
  // hypnotic drift: the fill colour slides along the row over the loop
  fg = mix(fg, fg * (0.75 + 0.25 * sin(c.x * 6.0 + cyc(1.0) + row)), 0.5);
  vec3 col = mix(bg, fg, t);

  // RGB split on the kick in the build
  float sp = 0.01 * quake;
  float tr = phrase(0, b + vec2(sp, 0.0), 0.0), tb = phrase(0, b - vec2(sp, 0.0), 0.0);
  col += (vec3(1.0, 0.0, 0.3) * max(tr - t, 0.0) + vec3(0.0, 0.6, 1.0) * max(tb - t, 0.0)) * build;

  // row seams: 6 px black lines at 4K
  float seam = smoothstep(0.0, 6.0 / (uRes.y / 6.0), min(ry, 1.0 - ry));
  col *= seam;

  // ---- flashes ----
  // phrase downbeats: full-wall flash in the next scheme's accent; seam (beat 0) = the drop, hardest
  float pf = smoothstep(0.2, 0.0, bp) * step(mod(uBeat, 16.0), 1.0);
  vec3 fc = phraseIdx < 0.5 ? WHITE : phraseIdx < 1.5 ? BLUE : phraseIdx < 2.5 ? VIOL : AMBER;
  col = mix(col, fc, pf * (phraseIdx < 0.5 ? 0.95 : 0.7));
  // build: every bar strobes a single row white (row index walks down the wall)
  float stro = step(48.0, uBeat) * smoothstep(0.25, 0.0, fract(uBeat * 2.0)) * step(abs(row - mod(floor(uBeat * 2.0), 6.0)), 0.5);
  col = mix(col, WHITE, stro * 0.6);

  col = crushBlacks(col, 0.005);
  fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
