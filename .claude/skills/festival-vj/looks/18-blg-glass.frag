// phrases: BLG
// sdf: on
// 18 / BLG GLASS SHATTER: a slab of glass bending neon light, cracks on the build, explodes on the drop, rewinds and heals   (energy 5→10→6)
// North star: luxury crime-scene: thick bevelled glass letters refracting moving neon. The drop blows it into shards that fly
//             at the camera in slow-motion depth layers; the outro rewinds time and the glass heals perfectly at the seam.
// Zones:   [backdrop: drifting neon light bars + bokeh]  [glass: bevel, refraction with dispersion, Fresnel edge, specular sweep]
//          [cracks: glowing fracture web spreading from the impact point]  [shards: 8 depth layers, edges lit]  [light: drop flash, shockwave]
// Story:   1-4 GLASS (light sweeps) · 5-8 CRACK (web spreads, quake) · 9 SHATTER · 9-12 SHARDS drift in slow-mo · 13-16 REWIND → healed
// Palette: black · burgundy · blood red · hot pink · soft pink · electric blue · white-hot

#ifndef TAPS
#define TAPS 3
#endif
const vec3 WHITE = vec3(1.0, 0.95, 0.97);
const vec3 RED   = vec3(0.88, 0.06, 0.18);
const vec3 PINK  = vec3(1.0, 0.18, 0.53);
const vec3 SOFT  = vec3(1.0, 0.62, 0.78);
const vec3 BLUE  = vec3(0.12, 0.24, 1.0);
const vec3 BURG  = vec3(0.29, 0.016, 0.094);
const float FILL = 0.78, MAXH = 0.5;
const vec2 IMPACT = vec2(0.06, 0.03);

mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float kick(float bp, float rel) { return (1.0 - exp(-bp * 40.0)) * exp(-bp * rel); }

// backdrop: slanted neon bars drifting (whole cycles per loop) + bokeh
vec3 backdrop(vec2 q, float b) {
  vec3 c = BURG * 0.08 * (1.0 - length(q) * 0.6);
  vec2 r = rot(0.35) * q;
  for (int i = 0; i < 6; i++) {
    float fi = float(i);
    float h = hash12(vec2(fi, 4.2));
    float x = fract(h + b / 64.0 * (1.0 + mod(fi, 3.0)) * (mod(fi, 2.0) < 0.5 ? 1.0 : -1.0)) * 3.6 - 1.8;
    vec3 col = fi < 2.0 ? PINK : fi < 4.0 ? BLUE : RED;
    float w = 0.02 + 0.05 * hash12(vec2(fi, 8.1));
    c += col * exp(-abs(r.x - x) / w) * (0.5 + 0.5 * kick(fract(b), 3.0)) * 0.9;
    c += WHITE * exp(-abs(r.x - x) / (w * 0.15)) * 0.25;
  }
  for (int i = 0; i < 10; i++) {
    float fi = float(i);
    vec2 bc = vec2(hash12(vec2(fi, 1.0)) * 3.4 - 1.7, hash12(vec2(fi, 2.0)) * 1.8 - 0.9);
    bc.x += 0.15 * sin(TAU * b / 64.0 * 2.0 + fi);
    float rr = 0.04 + 0.07 * hash12(vec2(fi, 3.0));
    float bk = smoothstep(rr, rr * 0.8, length(q - bc));
    c += mix(PINK, BLUE, hash12(vec2(fi, 5.0))) * bk * 0.12;
  }
  return c;
}

// voronoi: x = F1 dist, y = distance to cell border, z = cell id hash
vec3 voro(vec2 x) {
  vec2 n = floor(x), f = fract(x), mg, mr;
  float md = 8.0;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    vec2 g = vec2(float(i), float(j));
    vec2 o = vec2(hash12(n + g), hash12(n + g + 17.3));
    vec2 r = g + o - f;
    float d = dot(r, r);
    if (d < md) { md = d; mr = r; mg = g; }
  }
  float bd = 8.0;
  for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) {
    vec2 g = mg + vec2(float(i), float(j));
    vec2 o = vec2(hash12(n + g), hash12(n + g + 17.3));
    vec2 r = g + o - f;
    if (dot(mr - r, mr - r) > 0.00001) bd = min(bd, dot(0.5 * (mr + r), normalize(r - mr)));
  }
  return vec3(sqrt(md), bd, hash12(n + mg + 3.7));
}

// glyph distance at q (screen q units)
float glyph(vec2 q) {
  float asp = uRes.x / uRes.y;
  return phraseDistQ(0, q / vec2(asp, 1.0) + 0.5, FILL, MAXH);
}

// explosion progress: 0 intact → 1 blown out; rewinds in the outro
float explode(float b) {
  float e1 = 1.0 - pow(1.0 - clamp((b - 32.0) / 12.0, 0.0, 1.0), 3.0);
  float e2 = smoothstep(50.0, 63.5, b);
  return e1 * (1.0 - e2);
}

vec3 glass(vec2 q, vec2 pl, float d, float bd, float edgeScale, float b, float layerTint) {
  float bev = smoothstep(-0.002, 0.035, -d);
  vec2 gd = vec2(glyph(pl + vec2(0.004, 0.0)) - glyph(pl - vec2(0.004, 0.0)), glyph(pl + vec2(0.0, 0.004)) - glyph(pl - vec2(0.0, 0.004))) / 0.008;
  vec2 n = gd * (1.0 - bev) * 0.9;                       // bevel tilts the surface near the edges
  n += vec2(cos(layerTint * 6.0), sin(layerTint * 6.0)) * 0.06 * step(0.001, layerTint);   // shards tilt → different refraction
  vec3 col;
  vec2 rq = q * 0.9 + n * 0.22;                                               // magnify + bend through the slab
  col.r = backdrop(rq * 1.03, b).r;
  col.g = backdrop(rq, b).g;
  col.b = backdrop(rq * 0.97, b).b;
  col = col * 1.6 + SOFT * 0.05;
  // studio softbox reflection: bright top, dark bottom, bent by the bevel
  float sb = smoothstep(-0.1, 0.35, pl.y * 2.0 + n.y * 0.8 + 0.1 * sin(pl.x * 3.0));
  col += mix(BLUE * 0.04, WHITE * 0.22, sb) * (0.6 + 0.4 * (1.0 - bev));
  // tumbling shards flash as they catch the light
  float glint = pow(0.5 + 0.5 * sin(layerTint * 40.0 + b * TAU * 0.5), 24.0);
  col += WHITE * glint * exp(-abs(dot(pl, vec2(0.8, 0.6)) * 30.0 - sin(layerTint * 13.0 + b) * 3.0)) * step(0.001, layerTint) * 1.2;
  float fres = 1.0 - bev;
  col += WHITE * pow(fres, 3.0) * 0.6;                                          // bright bevel edge
  // specular sweep across the glass on each bar
  float sw = fract(b / 4.0) * 3.4 - 1.7;
  col += WHITE * exp(-abs(dot(pl, normalize(vec2(1.0, 0.6))) - sw) * 18.0) * 0.5;
  // fracture edges
  col += mix(SOFT, WHITE, 0.5) * exp(-max(bd, 0.0) * 600.0 / edgeScale) * 0.9;
  return col;
}

vec3 render(vec2 uv0, float b) {
  float asp = uRes.x / uRes.y;
  float bp = fract(b);
  float build = smoothstep(16.0, 32.0, b) * step(b, 32.0);
  float peak = step(32.0, b) * step(b, 48.0);
  float dropHit = step(32.0, b) * exp(-(b - 32.0) * 1.4);
  float e = explode(b);

  float qa = kick(bp, 5.0) * (build * 1.3 + dropHit * 1.6 + peak * 0.4) + build * build * 0.4;
  vec2 shake = vec2(sin(TAU * b * 3.0) * 0.6 + sin(TAU * b * 7.0 + 1.3) * 0.4,
                    sin(TAU * b * 5.0 + 0.7) * 0.6 + sin(TAU * b * 11.0 + 2.1) * 0.4) * 0.012 * qa;
  vec2 q = (uv0 - 0.5 + shake) * vec2(asp, 1.0) * (1.0 - 0.02 * kick(bp, 4.0) * (1.0 - build));

  vec3 col = backdrop(q, b);
  const float CELL = 11.0;

  if (e < 0.0005) {
    // ---- intact (or cracking) slab ----
    float d = glyph(q);
    if (d < 0.002) {
      vec3 v = voro((q - IMPACT) * CELL * (1.0 + 0.6 * exp(-length(q - IMPACT) * 3.0)));
      float reach = build * 1.6 + step(56.0, b) * (1.0 - smoothstep(60.0, 63.6, b)) * 1.6;   // web spreads, then heals at the seam
      float jag = 0.08 * (hash12(floor((q - IMPACT) * 40.0)) - 0.5);
      float crack = step(length(q - IMPACT) + jag, reach * 0.9);
      float bd = mix(1.0, v.y, crack);
      col = mix(col, glass(q, q, d, bd, 1.0, b, 0.0), smoothstep(0.0015, -0.0005, d));
      col += PINK * exp(-max(v.y, 0.0) * 300.0) * crack * (0.5 + 1.5 * kick(bp, 4.0)) * build;   // cracks glow with the build
    }
    col += WHITE * exp(-abs(d) * 400.0) * 0.25;                                   // outer rim line
  } else {
    // ---- shards: 8 depth layers, each a uniform zoom toward the camera about the impact ----
    float bestZ = 0.0; vec3 shard = vec3(0.0);
    for (int k = 0; k < 8; k++) {
      float fk = float(k);
      float hk = hash12(vec2(fk, 9.3));
      float z = 1.0 + e * (0.15 + 3.2 * hk * hk);
      float ang = e * (hk - 0.5) * 1.4;
      vec2 drift = e * vec2((hash12(vec2(fk, 2.2)) - 0.5) * 0.5, -0.25 * e * hash12(vec2(fk, 3.3)));
      vec2 pk = rot(-ang) * ((q - IMPACT - drift) / z) + IMPACT;
      vec3 v = voro((pk - IMPACT) * CELL * (1.0 + 0.6 * exp(-length(pk - IMPACT) * 3.0)));
      if (floor(v.z * 8.0) != fk) continue;
      float d = glyph(pk);
      if (d >= 0.0 || z <= bestZ) continue;
      float px = 1.5 / uRes.y / z;
      float fade = (1.0 - smoothstep(2.0, 3.4, z)) * smoothstep(0.0, px, v.y - 0.008) * smoothstep(0.0, px, -d);
      vec3 g = glass(q, pk, d, v.y - 0.01, z, b, hk + 0.1);
      g *= 1.0 + 0.6 * (z - 1.0);                                                 // shards near the lens catch more light
      shard = mix(col, g, fade); bestZ = z;
    }
    if (bestZ > 0.0) col = shard;
  }

  // drop: white flash + shockwave from the impact
  float sr = (b - 32.0) * 1.6;
  col += mix(WHITE, PINK, 0.3) * exp(-abs(length(q - IMPACT) - sr) * 30.0) * step(32.0, b) * exp(-(b - 32.0) * 0.8) * 1.5;
  col = mix(col, WHITE * 3.0, step(32.0, b) * smoothstep(0.25, 0.0, b - 32.0));
  // peak: kick pulse rings from the impact
  col += BLUE * exp(-abs(length(q - IMPACT) - bp * 1.4) * 40.0) * (1.0 - bp) * peak * 0.5;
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
