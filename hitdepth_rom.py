"""Hit depth y alcance de tiro del ROM (vivo = aterrizaje tras golpe).

Para cada aterrizaje vivo:
  - z_golpe (m) en el frame del ultimo golpe (volteo de vy real)
  - z_bote  (m)
  - alcance = z_bote - z_golpe (signo via lado: se imprime distancia recorrida)
  - t_vuelo = gap/60 s ;  v_horizontal = alcance / t_vuelo

Compara con nuestro clon (cap: alcance = 11,885+|z|-0,7 siempre).
"""
from pathlib import Path
import struct
import collections

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
T3 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin")
REC2, REC3 = 1093, 1092
FL, FC, RED = 168, 344, 248
PARED_Y0, PARED_Y1 = 103, 120
UMBRAL_VY, REPOSO, ARRANQUE = 4, 60, 400
BH = 11.885
U_FAR, U_NEAR = 80.0, 96.0


def es_pared(a, b, y16):
    if not PARED_Y0 <= y16 <= PARED_Y1:
        return False
    if (a < 0) == (b < 0):
        return False
    r = abs(b) / abs(a) if a else 9.9
    return 0.33 <= r <= 0.55


def s16(b, o):
    v = b[o] | (b[o + 1] << 8)
    return v - 65536 if v & 0x8000 else v


def a_m(y16):
    return -(RED - y16) * BH / U_FAR if y16 < RED else (y16 - RED) * BH / U_NEAR


d2 = T2.read_bytes()
n2 = len(d2) // REC2
vy = [s16(d2, i * REC2 + 4 + 0x422) for i in range(n2)]
y16s = [d2[i * REC2 + 4 + 0x42F] | (d2[i * REC2 + 4 + 0x430] << 8) for i in range(n2)]
golpes = []
for i in range(1, n2):
    a, b = vy[i - 1], vy[i]
    if a != 0 and b != 0 and (a < 0) != (b < 0):
        if abs(a) + abs(b) >= UMBRAL_VY and not es_pared(a, b, y16s[i]):
            golpes.append(i)
    elif abs(a) <= REPOSO and abs(b) >= ARRANQUE and not es_pared(a, b, y16s[i]):
        golpes.append(i)
setg = set(golpes)

idx2 = {struct.unpack_from("<I", d2, i * REC2)[0]: i for i in range(n2)}
d3 = T3.read_bytes()
n3 = len(d3) // REC3
botes = []
for i in range(n3):
    off = i * REC3
    fr = struct.unpack_from("<I", d3, off)[0]
    w = off + 4
    y16 = d3[w + (0x142F - 0x1000)] | (d3[w + (0x1430 - 0x1000)] << 8)
    botes.append((idx2[fr], y16))

zg, zb, tv, alc = [], [], [], []
for k, (idx, y16b) in enumerate(botes):
    previo = botes[k - 1][0] if k > 0 else -1
    anteriores = [g for g in golpes if previo < g <= idx]
    if not anteriores:
        continue
    g = anteriores[-1]
    z0 = a_m(y16s[g])
    z1 = a_m(y16b)
    t = (idx - g) / 60.0
    zg.append(z0)
    zb.append(z1)
    tv.append(t)
    alc.append(abs(z1 - z0))


def pct(xs, ps):
    xs = sorted(xs)
    return {p: round(xs[min(len(xs) - 1, int(p / 100 * len(xs)))], 2) for p in ps}


print(f"n = {len(zg)}")
print(f"z_golpe (m, signo con lado) percentiles: {pct(zg, (5,25,50,75,95))}")
print(f"|z_golpe| percentiles                 : {pct([abs(x) for x in zg], (5,25,50,75,95))}")
print(f"z_bote percentiles                    : {pct(zb, (5,25,50,75,95))}")
print(f"t_vuelo s percentiles                 : {pct(tv, (5,25,50,75,95))}")
print(f"alcance |dz| m percentiles            : {pct(alc, (5,25,50,75,95))}")
vh = [a / t for a, t in zip(alc, tv)]
print(f"v_horizontal m/s percentiles          : {pct(vh, (5,25,50,75,95))}")

# histograma alcance
h = collections.Counter(min(12, int(a / 2)) for a in alc)
print("\nhistograma alcance (tiras de 2 m):")
for k in range(13):
    c = h.get(k, 0)
    print(f"  {k*2:2d}-{k*2+2:2d} m: {c:4d} {'#' * (c // 3)}")

# z_golpe histograma en signo
h2 = collections.Counter()
for z in zg:
    b = int(z)
    h2[(b // 2) * 2] += 1
print("\nhistograma z_golpe (tiras de 2 m, signo: neg = lejos, pos = cerca):")
for k in sorted(h2):
    print(f"  {k:+3d} m: {h2[k]:4d} {'#' * (h2[k] // 3)}")
