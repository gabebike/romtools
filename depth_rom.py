"""v de profundidad del ROM en METROS con escala por lado
(fondo lejano: 80 bg-units = 11,885 m; fondo cercano: 96 bg-units =
11,885 m). Percentiles de los 577 vivos y histograma en metros, para
comparar con nuestros landings_nosotros (v en metros ya).

Aviso: el bg es perspectiva, la escala por lado es aproximacion lineal
entre red y fondo (los laterales son rectas => affine por tramos).
"""
from pathlib import Path
import struct
import collections

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
T3 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin")
REJ = Path(r"R:\Documents\Mesen2\LuaScriptData\vuelca_rejilla\rejilla.bin").read_bytes()[:4096]
REC2, REC3 = 1093, 1092
FL, FC, RED = 168, 344, 248
PARED_Y0, PARED_Y1 = 103, 120
UMBRAL_VY, REPOSO, ARRANQUE = 4, 60, 400
BH = 11.885
U_FAR, U_NEAR = 80.0, 96.0   # bg-units por 11,885 m por lado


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
    x16 = d3[w + (0x142B - 0x1000)] | (d3[w + (0x142C - 0x1000)] << 8)
    y16 = d3[w + (0x142F - 0x1000)] | (d3[w + (0x1430 - 0x1000)] << 8)
    botes.append((idx2[fr], x16, y16))

vivos = []
for k, (idx, x16, y16) in enumerate(botes):
    previo = botes[k - 1][0] if k > 0 else -1
    if any(g in setg for g in range(previo + 1, idx + 1)):
        if y16 < RED:
            zm = -(RED - y16) * BH / U_FAR
        else:
            zm = (y16 - RED) * BH / U_NEAR
        vivos.append((x16, y16, zm))

zs = sorted(abs(z) for _, _, z in vivos)
n = len(zs)


def pct(xs, ps):
    return {p: round(xs[min(len(xs) - 1, int(p / 100 * len(xs)))], 2) for p in ps}


print(f"ROM vivos n={n}")
print(f"|z| metros percentiles: {pct(zs, (5, 10, 25, 50, 75, 90, 95, 100))}")
v = [z / BH for z in zs]
print(f"v = |z|/11,885         : {pct(v, (5, 10, 25, 50, 75, 90, 95, 100))}")
h = collections.Counter(min(10, int(x * 10)) for x in v)
print("\nhistograma v (tiras de 0,1):")
for k in range(11):
    c = h.get(k, 0)
    print(f"  {k/10:.1f}-{(k+1)/10:.1f}: {c:4d} {'#' * (c // 3)}")

# histograma por z en metros, con signo (que lado)
lejos = [z for _, _, z in vivos if z < 0]
cerca = [z for _, _, z in vivos if z >= 0]
print(f"\nlandings lejos (z<0): {len(lejos)}, cerca (z>=0): {len(cerca)}")
print(f"  lejos |z| mediana {sorted(abs(x) for x in lejos)[len(lejos)//2]:.1f} m")
print(f"  cerca  z  mediana {sorted(cerca)[len(cerca)//2]:.1f} m")
