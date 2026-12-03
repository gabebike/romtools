"""Distribucion de los aterrizajes VIVOS del ROM (577): margen lateral
normalizado y profundidad. Sirve de referencia para calibrar la punteria
del clon (nuestra tasa LATERAL es 10,3% vs 0% del ROM).

- margen lateral u = (x16 - centro) / semiancho_celda0(fila)  -> |u| < 1 dentro
- profundidad   v = |y16 - 248| / 80   (0 = red, 1 = linea de fondo)

Ademas: histograma de semiancho por fila (forma del trapecio).
"""
from pathlib import Path
import struct
import collections

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
T3 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin")
REJ = Path(r"R:\Documents\Mesen2\LuaScriptData\vuelca_rejilla\rejilla.bin").read_bytes()[:4096]
REC2, REC3 = 1093, 1092
FL, FC = 168, 344
PARED_Y0, PARED_Y1 = 103, 120
UMBRAL_VY, REPOSO, ARRANQUE = 4, 60, 400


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


# --- limites de cancha por fila (trapecio)
limites = {}
for fila in range(64):
    cols = [c for c in range(64) if REJ[fila * 64 + c] == 0]
    if cols:
        limites[fila] = (min(cols) * 8, max(cols) * 8 + 7)
print("semiancho de cancha (celda 0) por fila y16 (centro x16=256):")
for fila in (21, 25, 30, 35, 42):
    if fila in limites:
        a, b = limites[fila]
        print(f"  fila {fila:2d} y16 {fila*8:3d}-{fila*8+7:3d}: "
              f"x16 {a:3d}..{b:3d}  semiancho {((a+b)//2 - a):3d} "
              f"(centro {(a+b)/2:.1f})")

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
        vivos.append((x16, y16))

print(f"\nvivos: {len(vivos)}")
us, vs = [], []
fuera_fuera = 0
for x16, y16 in vivos:
    fila = y16 // 8
    if fila in limites and FL <= y16 < FC + 1:
        a, b = limites[fila]
        c = (a + b) / 2
        h = (b - a) / 2
        u = abs(x16 - c) / h if h else 0
        us.append(u)
        if u >= 1:
            fuera_fuera += 1
    v = abs(y16 - 248) / 80.0
    vs.append(v)

us.sort()
vs.sort()


def pct(xs, ps):
    return {p: xs[min(len(xs) - 1, int(p / 100 * len(xs)))] for p in ps}


print(f"\n|u| margen lateral normalizado (1 = linea lateral): n={len(us)}")
print(f"  {pct(us, (50, 75, 90, 95, 99, 100))}")
print(f"  con |u|>=1 (fuera por lateral): {fuera_fuera}")
print("\nv profundidad (0=red, 1=linea de fondo):")
print(f"  {pct(vs, (5, 10, 25, 50, 75, 90, 95, 100))}")
cerca_fondo = sum(1 for v in vs if v > 0.95)
print(f"  botes con v>0,95 (a menos de 4 m del fondo): {cerca_fondo} "
      f"({100*cerca_fondo/len(vs):.1f}%)")

# histograma u en tiras de 0,1
h = collections.Counter(min(10, int(u * 10)) for u in us)
print("\nhistograma |u| (tiras de 0,1):")
for k in range(11):
    barra = "#" * (h.get(k, 0) // 3)
    print(f"  {k/10:.1f}-{(k+1)/10:.1f}: {h.get(k,0):4d} {barra}")
