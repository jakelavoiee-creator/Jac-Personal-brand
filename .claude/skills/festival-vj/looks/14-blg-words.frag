// phrases: B|L|G|BLG|ALL|I|WANT|NEED|IS
// 14 / BLG WORDS: kinetic type on the beat   (energy 5→10)
// North star: the wall talks to the room, one hit per beat: B · L · G · BLG · ALL I WANT IS BLG · ALL I NEED IS BLG.
// Zones:   [card: one phrase, centred, huge: letters fill 82% of the height, words 86% of the width]
//          [zoom echoes trailing each hit]  [hypnotic rings behind, travelling out once per beat]
// Story:   bars 1-2  B L G BLG ×2        bars 3-4  ALL I WANT IS · BLG (held, punched ×4)
//          bars 5-6  B L G BLG ×2 (quake builds)    bars 7-8  ALL I NEED IS · BLG ×4 (full earthquake)
//          bars 9-12 DROP: B L G BLG on 8th notes, style flips every beat, quake on every kick
//          bars 13-16 ALL I WANT IS BLG · ALL I NEED IS BLG, settling back to pulse
// Styles (change ≤ once per beat = ≤ 2.1 full-wall flips/s @124): white/black · black/blue · cyan outline/black · blue/white

const vec3 BLUE  = vec3(0.04, 0.17, 1.0);
const vec3 WHITE = vec3(1.0, 0.965, 0.91);
const vec3 CYAN  = vec3(0.25, 0.85, 1.0);
const vec3 VIOL  = vec3(0.48, 0.24, 1.0);

// phrase per beat (-1 = blank). Index into: B L G BLG ALL I WANT NEED IS
const int SEQ[64] = int[64](
  0,1,2,3, 0,1,2,3,      4,5,6,8, 3,3,3,3,
  0,1,2,3, 0,1,2,3,      4,5,7,8, 3,3,3,3,
  0,0,0,0, 0,0,0,0,      0,0,0,0, 0,0,0,0,      // drop bars: driven by 8ths below
  4,5,6,8, 3,3,3,3,      4,5,7,8, 3,3,3,3);

float card(int i, vec2 uv) {
  bool letter = i <= 2;
  vec2 b = phraseUV(i, uv, letter ? 0.9 : 0.8, letter ? 0.7 : 0.44);
  return phrase(i, b, 0.0);
}
float cardEdge(int i, vec2 uv) {
  bool letter = i <= 2;
  vec2 b = phraseUV(i, uv, letter ? 0.9 : 0.8, letter ? 0.7 : 0.44);
  return abs(phrase(i, b, 0.0) - phrase(i, b, 2.0));
}

void main() {
  vec2 uv0 = gl_FragCoord.xy / uRes;
  float asp = uRes.x / uRes.y;
  float beat = floor(uBeat);
  float bp = beatPh();
  bool drop = uBeat >= 32.0 && uBeat < 48.0;

  // which card, and time since it hit
  int idx; float tc;
  if (drop) {
    float e8 = floor(uBeat * 2.0);
    idx = int(mod(e8, 4.0)) == 3 ? 3 : int(mod(e8, 4.0));   // B L G BLG on 8ths
    tc = fract(uBeat * 2.0) * 0.5;
  } else { idx = SEQ[int(beat)]; tc = bp; }

  // ---- energy: pulse → quake (bars 5-8 build) → drop hits ----
  float build = smoothstep(16.0, 32.0, uBeat) * step(uBeat, 32.0);
  float dropE = drop ? 1.0 : 0.0;
  float j = floor(uBeat * 32.0);
  float quake = exp(-bp * 5.0) * (build * 1.2 + dropE * 1.3) + build * build * 0.3;
  vec2 shake = vec2(hash12(vec2(j, 1.0)) - 0.5, hash12(vec2(j, 2.0)) - 0.5) * 0.024 * quake;
  float calm = 1.0 - max(build, dropE);
  vec2 uv = (uv0 - 0.5) * (1.0 - 0.025 * kickEnv(6.0) * calm) + 0.5 + shake;

  // ---- style (flips at most once per beat) ----
  int style = int(mod(beat + floor(uBeat / 16.0), 4.0));
  if (!drop && idx >= 4) style = 0;                     // the sentence words stay clean white-on-black
  vec3 bg, fg;
  if (style == 0)      { bg = vec3(0.0); fg = WHITE; }
  else if (style == 1) { bg = BLUE;      fg = vec3(0.0); }
  else if (style == 2) { bg = vec3(0.0); fg = CYAN; }
  else                 { bg = WHITE;     fg = BLUE; }

  // ---- hypnotic rings behind (travel outward exactly one ring per beat) ----
  vec2 p = (uv - 0.5) * vec2(asp, 1.0);
  float rings = 0.5 + 0.5 * sin(length(p) * 28.0 - uBeat * TAU + sin(cyc(1.0) + atan(p.y, p.x) * 3.0) * 0.6);
  vec3 ringCol = mix(BLUE, VIOL, 0.5 + 0.5 * sin(cyc(2.0)));
  vec3 col = bg + (style == 0 || style == 2 ? ringCol * pow(rings, 6.0) * 0.22 : vec3(0.0));

  // ---- the card: punch-in scale + zoom echoes ----
  float punch = 1.0 + 0.14 * exp(-tc * 9.0) + 0.02 * dropE;
  vec2 cuv = (uv - 0.5) / punch + 0.5;
  float t = style == 2 ? cardEdge(idx, cuv) * 2.5 : card(idx, cuv);
  float echo = 0.0;
  for (int k = 1; k <= 4; k++) {
    float sc = 1.0 + float(k) * (0.05 + 0.25 * tc);
    echo += cardEdge(idx, (uv - 0.5) / (punch * sc) + 0.5) * pow(0.55, float(k));
  }
  echo *= (1.0 - tc) * (0.6 + 0.8 * dropE);

  // RGB split rides the quake
  float sp = 0.004 + 0.012 * quake;
  float tr = card(idx, cuv + vec2(sp, 0.0)), tb = card(idx, cuv - vec2(sp, 0.0));
  col = mix(col, fg, clamp(t, 0.0, 1.0));
  col += (vec3(1.0, 0.1, 0.5) * max(tr - t, 0.0) + vec3(0.1, 0.6, 1.0) * max(tb - t, 0.0)) * (0.3 + quake);
  col += (style == 1 || style == 3 ? vec3(0.0) : CYAN) * echo * 0.7;
  col -= (style == 1 || style == 3 ? vec3(1.0) : vec3(0.0)) * echo * 0.35;   // dark echoes on light walls

  // drop landing (beat 32): one big white hit
  col = mix(col, WHITE, step(32.0, uBeat) * step(uBeat, 32.12) * 0.9);

  col = crushBlacks(clamp(col, 0.0, 1.0), 0.005);
  col = grain(col, 0.02);
  fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
