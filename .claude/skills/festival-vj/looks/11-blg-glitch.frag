// 11 / SIGNAL HIJACK: wordmark glitch  (energy 9/10, drops + ID moments)   render with --text BLG
// North star: the artist's name hijacks the mainstage LED wall like a pirate broadcast breaking through.
// Zones:   [void: black + kick shockwave ring + laser tunnel floor/ceiling]
//          [wordmark: white core, magenta/cyan RGB split, outline echoes, halo]
//          [glitch layer: 16th-note slice tears, block datamosh, thick scanlines]
// Hierarchy: wordmark > glitch > shockwave > laser tunnel
// Timing:  kick = text punch +5%, split spike, shockwave ring, echo burst
//          16ths = random glitch gates (sparse in bars 1-3 of each phrase, dense in bar 4)
//          last beat of each 4-bar phrase = MELTDOWN (heavy tear + datamosh)
//          phrase downbeat = invert flash (4 per 30 s, photosensitivity-safe)
// Palette: black #000 · magenta #FF2BD6 · cyan #19E6FF · laser white #FFF6E8

const vec3 MAG = vec3(1.0, 0.17, 0.84);
const vec3 CYA = vec3(0.10, 0.90, 1.0);
const vec3 WHT = vec3(1.0, 0.965, 0.91);

float T(vec2 uv, float lod) { return textureLod(uText, uv, lod).r; }

void main() {
  vec2 uv0 = gl_FragCoord.xy / uRes;
  vec2 p = (gl_FragCoord.xy - 0.5 * uRes) / uRes.y;
  float asp = uRes.x / uRes.y;

  float bp = beatPh();
  float kick = kickEnv(7.0);
  float beatInPhrase = mod(uBeat, 16.0);
  float fill = step(12.0, beatInPhrase);                 // bar 4 of each phrase
  float melt = step(15.0, beatInPhrase);                 // last beat of each phrase
  float s16 = mod(floor(uBeat * 4.0), uBeats * 4.0);     // 16th-note index (wraps with the loop)

  // ---- glitch gate: deterministic per 16th note ----
  float gate = step(0.78 - 0.33 * fill - 0.45 * melt, hash12(vec2(s16, 3.1)));
  float g = gate * (0.45 + 0.55 * hash12(vec2(s16, 9.2)));
  g = max(g, melt * 0.85);

  // ---- UV corruption (applies to wordmark + background) ----
  vec2 uv = uv0;
  // slice tears: random-height horizontal bands shoved sideways
  float rows = 6.0 + floor(hash12(vec2(s16, 1.7)) * 34.0);
  float row = floor(uv.y * rows);
  float rh = hash12(vec2(row, s16 + 0.37));
  uv.x += (rh - 0.5) * 0.22 * g * step(0.45, hash12(vec2(row, s16 + 5.1)));
  // block datamosh: chunky blocks (LED-friendly) jump to the wrong place
  vec2 bsz = vec2(asp, 1.0) / (10.0 + 14.0 * hash12(vec2(s16, 4.4)));
  vec2 blk = floor(uv / bsz);
  float bh = hash12(blk + s16 * 1.31);
  uv += (vec2(hash12(blk + 7.7), hash12(blk + 2.3)) - 0.5) * 0.08 * step(1.0 - 0.22 * g, bh);
  // meltdown: vertical smear
  uv.y = mix(uv.y, floor(uv.y * 48.0) / 48.0 + 0.012 * sin(uv.x * 40.0 + s16), melt * 0.7);

  // ---- wordmark ----
  vec2 c = vec2(0.5);
  float punch = 1.0 + 0.05 * kick + 0.02 * melt;
  vec2 tuv = c + (uv - c) / punch;
  float split = 0.003 + 0.012 * kick + 0.03 * g;
  float w  = T(tuv, 0.0);
  float tm = T(tuv + vec2(split, 0.0015 * g), 0.0);
  float tc = T(tuv - vec2(split, 0.0015 * g), 0.0);
  vec3 word = max(MAG * tm, CYA * tc);
  // chrome sheen sweeping across the letters once per bar
  float sheen = smoothstep(0.08, 0.0, abs(uv0.x - (barPh() * 1.6 - 0.3) - (uv0.y - 0.5) * 0.4));
  word = mix(word, WHT * (1.0 + 0.6 * sheen), w);
  // thick scanlines across the type (period = 1/270 of height: no moire on LED pitch)
  float scan = 0.82 + 0.18 * step(0.5, fract(uv0.y * 270.0 + 0.5 * floor(uBeat)));
  word *= mix(1.0, scan, 0.6 + 0.4 * g);

  // outline echoes bursting out on each kick
  float spread = 0.05 + 0.22 * bp;
  float echo = 0.0;
  for (int k = 1; k <= 4; k++) {
    vec2 eu = c + (uv - c) / (1.0 + float(k) * spread);
    float edge = abs(T(eu, 0.0) - T(eu, 2.5));
    echo += edge * pow(0.62, float(k));
  }
  echo *= (1.0 - bp) * 1.8;

  // halo
  float halo = T(tuv, 6.5) * (0.35 + 0.65 * kick);

  // ---- background: void + shockwave + laser tunnel ----
  vec3 bg = vec3(0.0);
  float r = bp * 1.5;
  bg += CYA * exp(-abs(length(p * vec2(1.0, 1.15)) - r) * 28.0) * (1.0 - bp) * 0.9;
  for (int s = 0; s < 2; s++) {                           // floor (s=0) and ceiling (s=1)
    float yy = s == 0 ? -p.y : p.y;
    if (yy > 0.06) {
      float z = 0.32 / yy;
      float gz = z * 0.5 - uPhase * 16.0;                // 16 whole grid steps per loop = seamless
      float gx = p.x * z * 1.2 + 0.5;
      float fz = fwidth(gz), fx = fwidth(gx);
      float lz = 1.0 - smoothstep(fz * 0.6, fz * 1.8, min(fract(gz), 1.0 - fract(gz)));   // crisp ~2px lines
      float lx = 1.0 - smoothstep(fx * 0.6, fx * 1.8, min(fract(gx), 1.0 - fract(gx)));
      lz *= 1.0 - smoothstep(0.12, 0.35, fz);             // kill far rows before they mush into a fill
      lx *= 1.0 - smoothstep(0.12, 0.35, fx);
      float fade = smoothstep(3.5, 0.5, z) * (s == 0 ? 1.0 : 0.4);
      bg += MAG * max(lz, lx) * fade * (0.55 + 0.45 * kick);
    }
  }
  // signal noise in the void during glitches
  bg += WHT * step(0.985, hash12(vec2(floor(uv0.y * 540.0), s16))) * g * 0.6;

  // ---- composite ----
  float textCov = clamp(max(w, max(tm, tc)), 0.0, 1.0);
  vec3 col = bg * (1.0 - textCov);
  col += word;
  col += CYA * echo;
  col += mix(MAG, CYA, 0.5 + 0.5 * sin(cyc(4.0))) * halo * 0.55;

  // phrase-downbeat invert flash (4 per loop)
  float flash = smoothstep(0.16, 0.06, bp) * step(beatInPhrase, 1.0);   // ~70 ms hold, 4 per loop
  col = mix(col, WHT * (1.0 - textCov), flash);         // hard invert: white wall, letters punched out black

  col = crushBlacks(col, 0.01);
  col = grain(col, 0.025);
  fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
