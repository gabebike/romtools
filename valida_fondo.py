"""Valida visualmente los botes VIVOS clasificados como FONDO.

Para cada bote vivo FONDO imprime frame, x16/y16, y localiza su PNG
b_<frame>.png en traza_outs3. Tambien imprime algunos IN vivos de
control y todos los LATERAL (que son muertos) para contraste.

Ademas: los botes FONDO vivos deben caer al FINAL de un tramo de golpe
(el tiro que se va largo termina el punto/rally) => comprueba que el
siguiente golpe esta lejos o no existe.
"""
from pathlib import Path
import struct
import collections

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
T3 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin")
PNGS = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3")
REJ = Path(r"R:\Documents\Mesen2\LuaScriptData\vuelca_rejilla\rejilla.bin").read_bytes()[:4096]
REC2, REC3 = 1093, 1092
FL, FC = 168, 344
UMBRAL_VY = 4


def clasifica(x16, y16):
    if y16 >= 512:
        return "FONDO"
    if x16 >= 512:
        return "LATERAL"
    if REJ[(y16 // 8) * 64 + (x16 // 8)] == 0:
        return "IN"
    if y16 < FL or y16 >= FC:
        return "FONDO"
    return "LATERAL"


def s16(b, o):
    v = b[o] | (b[o + 1] << 8)
    return v - 65536 if v & 0x8000 else v


d2 = T2.read_bytes()
n2 = len(d2) // REC2
vy = [0] * n2
for i in range(n2):
    w = i * REC2 + 4
    vy[i] = s16(d2, w + 0x422)

golpes = [i for i in range(1, n2)
          if vy[i - 1] != 0 and vy[i] != 0 and (vy[i - 1] < 0) != (vy[i] < 0)
          and abs(vy[i - 1]) + abs(vy[i]) >= UMBRAL_VY]

d3 = T3.read_bytes()
n3 = len(d3) // REC3
idx2 = {}
for i in range(n2):
    idx2[struct.unpack_from("<I", d2, i * REC2)[0]] = i

botes = []
for i in range(n3):
    off = i * REC3
    fr = struct.unpack_from("<I", d3, off)[0]
    w = off + 4
    x16 = d3[w + (0x142B - 0x1000)] | (d3[w + (0x142C - 0x1000)] << 8)
    y16 = d3[w + (0x142F - 0x1000)] | (d3[w + (0x1430 - 0x1000)] << 8)
    botes.append((idx2[fr], fr, x16, y16))

set_golpes = set(golpes)
vivos = []
for k, (idx, fr, x, y) in enumerate(botes):
    previo = botes[k - 1][0] if k > 0 else -1
    g = [gg for gg in golpes if previo < gg <= idx]
    vivos.append(bool(g))

fondos = []
for k, (idx, fr, x, y) in enumerate(botes):
    if not vivos[k] or clasifica(x, y) != "FONDO":
        continue
    # siguiente golpe: termina el tramo?
    sig = [g for g in golpes if g > idx]
    dsig = sig[0] - idx if sig else None
    png = PNGS / f"b_{fr:06d}.png"
    fondos.append((fr, x, y, dsig, png.exists()))

print(f"botes vivos FONDO: {len(fondos)}\n")
print(" frame    x16   y16  frames_hasta_siguiente_golpe  png")
for fr, x, y, dsig, hay in fondos:
    ds = "  (sin golpe mas)" if dsig is None else str(dsig)
    print(f" {fr:6d}  {x:4d}  {y:4d}   {ds:>22s}   {'si' if hay else 'NO'}")

# control: 5 IN vivos con su png
print("\ncontrol IN vivos:")
n = 0
for k, (idx, fr, x, y) in enumerate(botes):
    if vivos[k] and clasifica(x, y) == "IN" and (PNGS / f"b_{fr:06d}.png").exists():
        print(f"  frame {fr} x16={x} y16={y} png=b_{fr:06d}.png")
        n += 1
        if n >= 5:
            break

# distribucion: frames hasta el siguiente golpe segun clase
print("\nframes hasta el siguiente golpe (fin de tramo) por clase:")
dist = collections.defaultdict(list)
for k, (idx, fr, x, y) in enumerate(botes):
    if not vivos[k]:
        continue
    sig = [g for g in golpes if g > idx]
    if sig:
        dist[clasifica(x, y)].append(sig[0] - idx)
for c, ds in dist.items():
    ds.sort()
    print(f"  {c:8s} n={len(ds):3d}  mediana {ds[len(ds)//2]:4d} f  "
          f"p10 {ds[len(ds)//10]:3d}  p90 {ds[9*len(ds)//10]:4d}")
    rap = sum(1 for d in ds if d > 90)
    print(f"           sin golpe posterior en <=90 f (fin de punto): {rap} ({100*rap/len(ds):.0f}%)")
