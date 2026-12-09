// 01 / DEEP GROOVE  (energy 2/10: warm-up, 22:00-23:15)
// North star: midnight inside an old gasworks. Amber haze; the room breathes before the first drop.
// Zones:   [image plate + parallax]  [3 truss beams in haze]  [image god-rays]  [floating dust bokeh]
// Motion:  drift ellipse = 1 per 16 bars | zoom breath = 1 per 4 bars | kick glow = 8% per beat
// Palette: black #000 -> umber #2A0D04 -> amber #FF8C29 -> gold #FFDB8C. No cool tones in this look.

float depthAt(vec2 iuv) {
  float lb = luma(textureLod(uImage, iuv, 5.0).rgb);   // blurred brightness = "lit things are close"
  return clamp(0.55 * (1.0 - iuv.y) + 0.45 * lb, 0.0, 1.0); // + bottom of frame is closer (crowd)
}

vec3 amberRamp(float l) {
  vec3 c = mix(vec3(0.0), vec3(0.165, 0.05, 0.015), smoothstep(0.0, 0.25, l));
  c = mix(c, vec3(1.0, 0.55, 0.16), smoothstep(0.2, 0.72, l));
  return mix(c, vec3(1.0, 0.86, 0.55), smoothstep(0.68, 1.0, l));
}

vec3 motes(vec2 p) {
  vec3 acc = vec3(0.0);
  for (int i = 0; i < 36; i++) {
    float fi = float(i);
    float h1 = hash12(vec2(fi, 1.3)), h2 = hash12(vec2(fi, 7.1)), h3 = hash12(vec2(fi, 3.7));
    float rise = 1.0 + floor(h3 * 2.0);                 // 1 or 2 screens per loop: whole numbers = seamless
    float y = fract(h2 + uPhase * rise) * 1.4 - 0.7;    // wraps off-screen
    float x = (h1 - 0.5) * 1.9 + 0.025 * sin(cyc(2.0 + floor(h3 * 3.0)) + fi);
    float near = 0.25 + 0.75 * h3;
    float r = 0.0025 + 0.009 * near * near;             // near motes = bigger, softer bokeh
    float disc = smoothstep(r, r * (0.15 + 0.5 * near), length(p - vec2(x, y)));
    float twinkle = 0.55 + 0.45 * sin(cyc(8.0) + fi * 1.7);
    acc += vec3(1.0, 0.72, 0.42) * disc * twinkle * near * 0.45;
  }
  return acc;
}

void main() {
  vec2 uv = gl_FragCoord.xy / uRes;
  vec2 p = (gl_FragCoord.xy - 0.5 * uRes) / uRes.y;
  float kick = kickEnv(6.0);

  // ---- camera: slow elliptical drift + 4-bar zoom breath ----
  vec2 drift = vec2(cos(cyc(1.0)), 0.6 * sin(cyc(1.0))) * 0.02 + vec2(sin(cyc(2.0)), 0.0) * 0.005;
  float zoom = 1.09 + 0.016 * (0.5 - 0.5 * cos(cyc(4.0))) + 0.005 * kick;
  vec2 base = (uv - 0.5) / zoom + 0.5;

  // ---- 2.5D parallax from a pseudo depth map ----
  float d = depthAt(coverUV(base));
  d = depthAt(coverUV(base + drift * (d * 1.6 - 0.3)));
  vec2 iuv = coverUV(base + drift * (d * 1.6 - 0.3));
  vec3 img = texture(uImage, iuv).rgb;

  // ---- amber grade (70% graded, 30% source colour) ----
  vec3 col = mix(img, amberRamp(luma(img)), 0.7) * 0.82;

  // ---- volumetric haze (loopable fbm: rises 1 screen per loop, morphs 3 cells) ----
  float h = loopFbm(p * 2.0 + vec2(0.0, 0.0), vec2(4.0, 2.0), vec2(0.0, -1.0), 3.0, 5);
  h = smoothstep(0.25, 0.8, h);
  float hazeBand = smoothstep(-0.7, 0.35, p.y);          // lit air lives in the upper 2/3
  float breath = 0.7 + 0.3 * sin(cyc(4.0));               // 4-bar phrase swell

  // ---- 3 fixtures on a truss above frame, swaying beams ----
  vec3 beams = vec3(0.0);
  for (int i = 0; i < 3; i++) {
    float fi = float(i) - 1.0;
    vec2 src = vec2(fi * 0.6, 0.62);
    float ang = -fi * 0.28 + 0.2 * sin(cyc(1.0) + fi * 2.1) + 0.05 * sin(cyc(4.0) + fi);
    vec2 dir = normalize(vec2(sin(ang), -cos(ang)));
    vec2 v = p - src;
    float t = max(dot(v, dir), 0.0);
    float perp = length(v - dir * t);
    float w = 0.02 + t * 0.2;
    float cone = smoothstep(w, w * 0.1, perp) * exp(-t * 0.85);
    beams += vec3(1.0, 0.66, 0.3) * cone;
  }
  col += beams * (0.2 + 1.1 * h) * hazeBand * 1.0 * breath;
  col += vec3(0.9, 0.48, 0.18) * h * h * 0.1 * hazeBand;  // ambient lit haze

  // ---- god-rays pulled from the image's own highlights ----
  vec2 lp = vec2(0.5 + 0.06 * sin(cyc(1.0)), 0.95);
  vec2 stepv = (uv - lp) * (0.55 / 24.0);
  vec2 s = base; float wgt = 1.0; float rays = 0.0;
  for (int k = 0; k < 24; k++) {
    s -= stepv;
    rays += max(luma(textureLod(uImage, coverUV(s), 2.0).rgb) - 0.5, 0.0) * wgt;
    wgt *= 0.92;
  }
  col += vec3(1.0, 0.6, 0.26) * rays * 0.1 * (0.85 + 0.3 * kick);

  // ---- dust bokeh ----
  col += motes(p) * (0.6 + 0.4 * h);

  // ---- kick glow + finish ----
  col *= 1.0 + 0.08 * kick;
  col = aces(col * 1.2);
  col *= mix(0.12, 1.0, vignette(p, 0.3, 1.15));
  col = crushBlacks(col, 0.015);
  col = grain(col, 0.03);
  fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
