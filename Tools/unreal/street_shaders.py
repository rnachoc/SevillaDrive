"""Código HLSL de los materiales del mapa. Las distancias de textura van en metros y las de cámara en cm."""

# Color de una superficie: textura, grano fino que solo se ve de cerca y manchas a dos escalas.
TINTED = """
float near = saturate(1.0 - Z / 2500.0);
float3 rel = lerp(1.0, D / Mean, Contrast) * lerp(1.0, clamp(E.g / Fine, 0.5, 1.6), Grain * near);
float big = clamp(M.g / 0.245, 0.5, 1.45), small = clamp(M2.r / 0.27, 0.55, 1.4);
return saturate(Tint * rel * lerp(1.0, big, Stains) * lerp(1.0, small, Stains * 0.55) * lerp(0.90, 1.10, R));
"""
RELIEF = """
float near = saturate(1.0 - Z / 2500.0);
return normalize(float3(N.xy * K + F.xy * Grain * near, N.z));
"""
GLOSS = "return clamp(A.g * K * lerp(1.0, clamp(1.35 - 0.35 * M.g / 0.245, 0.8, 1.2), Stains), 0.05, 1.0);"
# Interior de una vivienda: el rayo cruza el vidrio y busca la cortina y las paredes de la habitación.
ROOM = """
float3 right = float3(-N.y, N.x, 0.0); float3 d = float3(dot(-V, right), -V.z, max(dot(V, N), 0.04)); float3 o = float3(UV.x, -UV.y, 0.0);
float h = frac(R * 17.31), h2 = frac(R * 53.77), h3 = frac(R * 91.13);
float2 c = o.xy + d.xy * (0.09 / d.z);
float gap = h < 0.30 ? 9.0 : h < 0.62 ? lerp(0.05, 0.38, h2) : -1.0;
float cover = smoothstep(gap - 0.015, gap + 0.015, abs(c.x)) * (h < 0.62 ? 1.0 : 0.86);
float folds = 0.72 + 0.28 * sin(c.x * lerp(48.0, 85.0, h2) + 0.7 * sin(c.y * 2.6 + h3 * 9.0));
float3 cloth = lerp(float3(0.66, 0.62, 0.53), h3 < 0.15 ? float3(0.42, 0.20, 0.13) : h3 < 0.3 ? float3(0.35, 0.42, 0.36) : float3(0.72, 0.70, 0.65), 0.8) * folds;
float3 t = float3(((d.x > 0.0 ? 1.7 : -1.7) - o.x) / (abs(d.x) < 1e-4 ? 1e-4 : d.x), ((d.y > 0.0 ? 2.55 : -0.95) - o.y) / (abs(d.y) < 1e-4 ? 1e-4 : d.y), 3.4 / d.z);
float s = min(t.x, min(t.y, t.z)); float3 p = o + d * s;
float3 wall = h2 < 0.4 ? float3(0.62, 0.55, 0.42) : h2 < 0.7 ? float3(0.60, 0.60, 0.57) : float3(0.45, 0.50, 0.46);
float2 q = p.xy - float2(lerp(-0.7, 0.7, h3), 0.75); float2 a = abs(q) - float2(0.42, 0.30);
if (s == t.z) wall = max(a.x, a.y) < 0.0 ? lerp(float3(0.10, 0.06, 0.03), float3(0.30, 0.26, 0.18), step(max(a.x, a.y), -0.05)) : wall;
if (s == t.y) wall = d.y > 0.0 ? 0.7 : float3(0.20, 0.10, 0.05);
"""
# Lo que ilumina el sol a través del vidrio: solo la cortina.
CURTAIN = ROOM + "return lerp(0.012, cloth * 0.40, cover);"
INSIDE = ROOM + """
float day = 0.030 * exp(-0.55 * p.z) + 0.004;
float lamp = R < Lit ? 1.0 : 0.0; float glow = lamp * lerp(0.35, 1.0, h3) * (0.35 + 0.65 * saturate(1.0 - length(p - float3(0.0, 2.2, 1.8)) / 3.4));
float3 room = wall * (day + Lamp * glow * 0.55);
return lerp(room, cloth * Lamp * lamp * 0.22, cover);
"""
# Interior de un comercio: suelo, techo con luces, mostrador y estantes con género distinto en cada local.
# Interiores de los comercios: el color ya iluminado viaja en las coordenadas. El FBX les da la vuelta en vertical.
ROOM = "return float3(A.x, 1.0 - A.y, B.x) * K;"
ROOM_ROUGH = "return lerp(0.85, 0.18, saturate(1.0 - B.y));"
# Luna: refleja un atardecer resumido. Arriba el cielo, en el horizonte el resplandor y abajo la calle.
PANE = """
float3 r = reflect(-V, N);
float3 sky = lerp(float3(1.0, 0.62, 0.36), float3(0.30, 0.42, 0.62), smoothstep(0.02, 0.55, r.z));
return lerp(float3(0.10, 0.085, 0.07), sky, smoothstep(0.10, 0.34, r.z)) * K;
"""
PANE_COVER = "float f = pow(1.0 - saturate(abs(dot(N, V))), 5.0); return 0.05 + 0.75 * f;"
SHOP = """
float3 right = float3(-N.y, N.x, 0.0); float3 d = float3(dot(-V, right), -V.z, max(dot(V, N), 0.04)); float3 o = float3(UV.x, -UV.y, 0.0);
d.xy += step(abs(d.xy), 1e-4) * 1e-4; float kind = Ware, h = frac(R * 57.3);
float3 t = float3(((d.x > 0.0 ? 1.9 : -1.9) - o.x) / d.x, ((d.y > 0.0 ? 2.75 : 0.0) - o.y) / d.y, 4.6 / d.z);
float s = min(t.x, min(t.y, t.z)); float3 p = o + d * s; float3 color; float glow = 0.0;
float3 wall = kind < 1.0 ? float3(0.34, 0.20, 0.10) : kind < 2.0 ? float3(0.66, 0.64, 0.58) : kind < 3.0 ? float3(0.55, 0.40, 0.20) : float3(0.42, 0.52, 0.50);
if (s == t.y && d.y > 0.0) { float2 g = frac(p.xz / float2(1.27, 1.3)) - 0.5; glow = smoothstep(0.13, 0.08, length(g * float2(1.27, 1.3))); color = 0.62; }
else if (s == t.y) { float2 g = floor(p.xz / 0.33); color = fmod(abs(g.x + g.y), 2.0) < 1.0 ? wall * 0.55 : float3(0.40, 0.36, 0.30); }
else {
  float2 q = float2(s == t.z ? p.x : p.z, p.y) / float2(kind < 1.0 ? 0.11 : 0.34, 0.40); float2 id = floor(q), f = frac(q);
  float k = frac(sin(dot(id, float2(12.9898, 78.233)) + R * 40.0) * 43758.5453), k2 = frac(k * 91.7);
  float shelf = step(0.92, f.y); float2 m = f - float2(0.5, 0.0);
  float item = kind < 1.0 ? step(abs(m.x), f.y < 0.5 ? 0.30 : 0.13) * step(f.y, 0.55 + 0.25 * k) : kind < 2.0 ? step(length(f - float2(0.5, 0.42)), 0.36) : step(abs(m.x), 0.25 + 0.2 * k2) * step(f.y, 0.25 + 0.5 * k);
  float3 goods = kind < 1.0 ? lerp(float3(0.05, 0.12, 0.04), float3(0.35, 0.16, 0.03), k2) : kind < 2.0 ? (length(f - float2(0.5, 0.42)) < 0.22 ? float3(0.75, 0.74, 0.70) : lerp(float3(0.05, 0.13, 0.42), float3(0.70, 0.42, 0.05), step(0.6, k2)))
    : 0.12 + 0.5 * float3(k, k2, frac(k * 37.3));
  bool racks = p.y > 0.75 && p.y < 2.35 && k > 0.12; color = wall;
  if (p.y > 0.75 && p.y < 2.38) color = lerp(wall * 0.55, wall * 1.2, shelf); if (racks) color = lerp(color, goods, item * (1.0 - shelf)); }
float3 lo = float3(-1.5, 0.0, 2.7), hi = float3(0.7, 1.08, 3.3); float3 a = (lo - o) / d, b = (hi - o) / d; float3 n3 = min(a, b), f3 = max(a, b); float n = max(n3.x, max(n3.y, n3.z)), f1 = min(f3.x, min(f3.y, f3.z));
if (n < f1 && n > 0.0 && n < s) { s = n; p = o + d * s; glow = 0.0; color = p.y > 1.06 ? float3(0.55, 0.52, 0.47) : wall * 0.45 * (0.85 + 0.15 * step(0.06, frac(p.x / 0.42))); }
float light = 0.40 + 0.60 * saturate(p.y / 2.6); light *= 1.0 - 0.35 * saturate(p.z / 4.6);
float open = h < 0.88 ? 1.0 : 0.04;
return (color * light * C * G + glow * C * G * 6.0) * open;
"""
LINEN = "float band = Stripes > 0.5 ? step(0.5, frac(UV.x / 0.36)) : 0.0; return saturate(lerp(Tint, float3(0.70, 0.66, 0.56), band) * lerp(1.0, D / Mean, 0.8) * lerp(1.0, clamp(M.g / 0.245, 0.6, 1.3), 0.35));"
LEAVES = """
float2 p = frac(UV); float2 id = floor(UV); float h = frac(sin(dot(id, float2(12.9898, 78.233))) * 43758.5453); float h2 = frac(h * 57.31);
float fine = saturate(1.0 - 14.0 * max(fwidth(UV.x), fwidth(UV.y))); float side = abs(p.x - 0.5);
float rib = exp(-side * 42.0) * 0.5 + 0.10 * sin((p.y + side * 1.3) * 62.0) * (1.0 - exp(-side * 14.0));
float3 c = Tint * lerp(0.70, 1.30, h) * lerp(0.84, 1.16, R);
c = lerp(c, c * float3(1.9, 1.35, 0.55), step(1.0 - Old, h2));
c *= lerp(0.30, 1.0, smoothstep(0.30, 0.95, Crown.x)) * (1.0 + rib * fine);
return F > 0.0 ? c : lerp(c, dot(c, 0.45) + c * 0.55, 0.45);
"""
WIND = """
float3 p = P / 100.0; float gust = 0.55 + 0.45 * sin(T * 0.37 + dot(p.xy, float2(0.045, 0.031)));
float3 branch = float3(sin(T * 1.15 + dot(p, float3(0.5, 0.7, 0.4))), sin(T * 0.93 + dot(p, float3(0.8, 0.3, 0.6)) + 1.7), 0.35 * sin(T * 1.6 + p.x + p.y));
float3 flutter = float3(sin(T * 5.1 + dot(p, float3(9.0, 7.0, 11.0))), sin(T * 4.3 + dot(p, float3(8.0, 12.0, 6.0))), sin(T * 6.2 + dot(p, float3(11.0, 5.0, 9.0))));
return (branch * 3.2 + flutter * 0.55) * gust * saturate(1.0 - Crown.y);
"""
WINDOW = """
float2 cell = float2(3.3, 3.15); float2 g = UV / cell; float2 id = floor(g); float2 p = (frac(g) - 0.5) * cell;
float h = frac(sin(dot(id, float2(12.9898, 78.233))) * 43758.5453); float h2 = frac(h * 91.7);
float2 size = float2(0.52, h2 < 0.5 ? 1.05 : 0.75);
float2 aa = max(fwidth(UV), 0.002); float2 d = abs(p) - size;
float2 e = saturate(0.5 - d / aa); float2 f = saturate(0.5 - (d - 0.12) / aa);
float open = N.z > 0.5 ? 0.0 : e.x * e.y; float frame = N.z > 0.5 ? 0.0 : f.x * f.y;
"""
WALLS = WINDOW + """
if (N.z > 0.5) return Roof;
float3 wall = Tint * lerp(1.0, D / float3(0.407, 0.366, 0.350), 0.6);
float slats = 0.75 + 0.25 * saturate(sin(p.y * 90.0) / max(aa.y * 60.0, 1.0));
float3 inside = h < 0.35 ? float3(0.03, 0.07, 0.04) * slats : h < 0.55 ? float3(0.42, 0.40, 0.35) * slats : float3(0.02, 0.022, 0.026);
inside *= lerp(0.35, 1.0, saturate((p.y + size.y) / 0.25));
return lerp(lerp(wall, float3(0.62, 0.57, 0.48), frame), inside, open);
"""
SHINE = WINDOW + "return lerp(0.9, h < 0.55 ? 0.6 : 0.12, open);"
LIT = WINDOW + "return open * step(0.80, h) * lerp(0.4, 1.0, h2) * float3(1.0, 0.62, 0.28) * 0.10;"
# Rachas de viento que rizan el agua a trozos, de 0 a 1.
GUST = "float gust = smoothstep(-0.35, 0.75, sin(p.x * 0.043 + T * 0.06 + 1.9 * sin(p.y * 0.029 - T * 0.025)) * sin(p.y * 0.038 + 1.4 * sin(p.x * 0.019 + T * 0.02)));"
WAVES = """
float2 p = P.xy / 100.0; float far = D / 100.0; float2 slope = 0; float wave = 7.0; """ + GUST + """
p += 0.9 * float2(sin(p.y * 0.21 + T * 0.13), sin(p.x * 0.17 - T * 0.11));
p += 0.22 * float2(sin(p.y * 1.1 + T * 0.4 + 2.0 * sin(p.x * 0.37)), sin(p.x * 0.9 - T * 0.3 + 2.0 * sin(p.y * 0.41)));
float calm = 0.42 + 0.85 * gust;
for (int i = 0; i < 9; ++i) {
  float a = 2.1 + 1.9 * sin(i * i * 2.4 + 0.7); float2 dir = float2(cos(a), sin(a)); float k = 6.2832 / wave;
  slope += dir * cos(dot(dir, p) * k + T * sqrt(9.8 * k) * 0.45 + i * 1.7) * 0.016 * pow(wave / 7.0, 0.18) * saturate(wave * 220.0 / far);
  wave *= 0.63; }
return normalize(float3(-slope * calm, 1.0));
"""
# Verde turbio al mirar hacia abajo y casi negro al ras.
RIVER = """
float2 p = P.xy / 100.0; """ + GUST + """
float mud = 0.5 + 0.5 * sin(p.x * 0.011 + 2.3 * sin(p.y * 0.008) + 1.1 * sin(p.y * 0.031));
return lerp(float3(0.010, 0.017, 0.011), lerp(float3(0.030, 0.045, 0.024), float3(0.052, 0.056, 0.028), mud), saturate(V.z * 1.6)) * (0.9 + 0.2 * gust);
"""
RIPPLED = "float2 p = P.xy / 100.0; " + GUST + " return lerp(0.03, 0.12, saturate(D / 40000.0)) + 0.045 * gust;"
