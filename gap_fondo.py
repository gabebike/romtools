"""Comprueba que los 32 botes vivos FONDO son ATERRIZAJES de tiro
(gap golpe->bote de vuelo normal) y no botes muertos infiltrados.

Para cada bote vivo mide:
  - frames desde el ultimo golpe hasta el bote (vuelo normal ~20-120 f)
  - frames desde el bote hasta el siguiente golpe (fin de tramo)
Y compara la distribucion del gap por clase (IN vs FONDO).
Si los FONDO tienen gap de vuelo normal => son tiros que se van largos.
Si tienen gap enorme (>200 f) => eran botes muertos con un golpe lejano
en la ventana (falsos vivos).
"""
from pathlib import Path
import struct
import collections

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
T3 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin")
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
vy = [s16(d2, i * REC2 + 4 + 0x422) for i in range(n2)]
golpes = [i for i in range(1, n2)
          if vy[i - 1] != 0 and vy[i] != 0 and (vy[i - 1] < 0) != (vy[i] < 0)
          and abs(vy[i - 1]) + abs(vy[i]) >= UMBRAL_VY]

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
    botes.append((idx2[fr], fr, x16, y16))

setg = set(golpes)
gaps = collections.defaultdict(list)
vistos = []
for k, (idx, fr, x16, y16) in enumerate(botes):
    previo = botes[k - 1][0] if k > 0 else -1
    anteriores = [g for g in golpes if previo < g <= idx]
    if not anteriores:
        continue  # muerto
    gap = idx - anteriores[-1]
    c = clasifica(x16, y16)
    gaps[c].append(gap)
    if c == "FONDO":
        vistos.append((fr, x16, y16, gap))

print("frames desde el ULTIMO golpe hasta el bote (vivo), por clase:")
for c in ("IN", "FONDO", "LATERAL"):
    gs = sorted(gaps.get(c, []))
    if not gs:
        print(f"  {c:8s} n=0")
        continue
    print(f"  {c:8s} n={len(gs):3d}  min {gs[0]:3d} p10 {gs[len(gs)//10]:3d} "
          f"med {gs[len(gs)//2]:3d} p90 {gs[9*len(gs)//10]:3d} max {gs[-1]:4d}")

print("\nlos FONDO vivos (frame, x16, y16, gap_golpe_bote):")
for fr, x16, y16, gap in vistos:
    marca = "  <-- gap raro!" if gap > 150 else ""
    print(f"  {fr:6d}  {x16:4d}  {y16:4d}   {gap:3d}{marca}")

# histograma grosera de gaps
h = collections.Counter()
for c, gs in gaps.items():
    for g in gs:
        h[(c, "<=60" if g <= 60 else "61-120" if g <= 120 else "121-200" if g <= 200 else ">200")] += 1
print("\nhistograma gap por clase:")
for c in ("IN", "FONDO", "LATERAL"):
    row = {k[1]: v for k, v in h.items() if k[0] == c}
    print(f"  {c:8s} {row}")
