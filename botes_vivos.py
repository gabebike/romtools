"""Clasifica los 962 botes de traza3 en VIVOS/MUERTOS y calcula la tasa
FONDO/LATERAL del ROM a nivel de TIRO.

Senal de GOLPE: inversion del signo de vy (la pelota va y vuelve por la pista;
el bote NO invierte vy, solo lo reduce por friccion). Se descartan inversiones
con velocidad casi nula (ruido).

Un bote es VIVO si hubo al menos un golpe despues del bote anterior y antes de
este: es el aterrizaje de un tiro. Los botes MUERTOS son la pelota rebotando
despues del punto y NO cuentan como aterrizaje de tiro.

Regla IN/OUT: rejilla $7E9000 (celda 0 = cancha => IN).
FONDO = y16 fuera de [168,344); LATERAL = y16 dentro pero celda != 0.
"""
from pathlib import Path
import struct
import collections

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
T3 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin")
REJ = Path(r"R:\Documents\Mesen2\LuaScriptData\vuelca_rejilla\rejilla.bin").read_bytes()[:4096]
REC2, REC3 = 1093, 1092
FL, FC = 168, 344
UMBRAL_VY = 4  # suma de |vy| antes/despaues minima para creer la inversion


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


print("cargando traza2...")
d2 = T2.read_bytes()
n2 = len(d2) // REC2
vy = [0] * n2
for i in range(n2):
    w = i * REC2 + 4
    vy[i] = s16(d2, w + 0x422)

# --- golpes = inversiones de signo de vy
golpes = []
mags = []
for i in range(1, n2):
    a, b = vy[i - 1], vy[i]
    if a != 0 and b != 0 and (a < 0) != (b < 0):
        m = abs(a) + abs(b)
        if m >= UMBRAL_VY:
            golpes.append(i)
            mags.append(m)
print(f"golpes detectados (inversion de vy, |vy| sum >= {UMBRAL_VY}): {len(golpes)}")
mags.sort()
if mags:
    print(f"  |vy| antes+despues: min {mags[0]} p25 {mags[len(mags)//4]} "
          f"med {mags[len(mags)//2]} p75 {mags[3*len(mags)//4]} max {mags[-1]}")
# cuantas inversiones descarta el umbral
tot_inv = sum(1 for i in range(1, n2)
              if vy[i - 1] != 0 and vy[i] != 0 and (vy[i - 1] < 0) != (vy[i] < 0))
print(f"  inversiones totales sin umbral: {tot_inv} (descartadas {tot_inv - len(golpes)})")

# --- botes de traza3 con su indice en traza2
d3 = T3.read_bytes()
n3 = len(d3) // REC3
idx2 = {}
for i in range(n2):
    idx2[struct.unpack_from("<I", d2, i * REC2)[0]] = i

botes = []  # (indice_traza2, x16, y16)
for i in range(n3):
    off = i * REC3
    fr = struct.unpack_from("<I", d3, off)[0]
    w = off + 4
    x16 = d3[w + (0x142B - 0x1000)] | (d3[w + (0x142C - 0x1000)] << 8)
    y16 = d3[w + (0x142F - 0x1000)] | (d3[w + (0x1430 - 0x1000)] << 8)
    botes.append((idx2[fr], x16, y16))
print(f"\nbotes traza3: {len(botes)}")

# --- vivo si hay golpe desde el bote anterior
set_golpes = set(golpes)
vivos = []
for k, (idx, _, _) in enumerate(botes):
    previo = botes[k - 1][0] if k > 0 else -1
    vivos.append(any(g in set_golpes for g in range(previo + 1, idx)))

nv = sum(vivos)
print(f"botes VIVOS (aterrizaje de tiro): {nv}; MUERTOS: {len(vivos) - nv}")
print(f"  (golpes totales {len(golpes)} -> coherencia: {nv} vivos vs {len(golpes)} golpes)")


def tasas(indices, etiqueta):
    c = collections.Counter(clasifica(x, y) for _, x, y in indices)
    t = sum(c.values())
    if not t:
        print(f"\n--- {etiqueta}: sin datos ---")
        return
    print(f"\n--- {etiqueta} (n={t}) ---")
    for k in ("IN", "FONDO", "LATERAL"):
        print(f"  {k:8s} {c.get(k,0):4d}  ({100*c.get(k,0)/t:5.1f}%)")


vivos_idx = [b for b, v in zip(botes, vivos) if v]
muertos_idx = [b for b, v in zip(botes, vivos) if not v]
tasas(vivos_idx, "BOTES VIVOS = aterrizajes de tiro")
tasas(muertos_idx, "BOTES MUERTOS = pelota post-punto")
tasas(botes, "TODOS los botes de traza3")

# --- comparacion
print("\n=== COMPARACION A NIVEL DE TIRO ===")
print("  Godot (380 golpes): FONDO  0 ( 0.0%), LATERAL 39 (10.3%)")
c = collections.Counter(clasifica(x, y) for _, x, y in vivos_idx)
t = sum(c.values())
if t:
    print(f"  ROM   ({t} tiros):   FONDO {c.get('FONDO',0):2d} "
          f"({100*c.get('FONDO',0)/t:4.1f}%), LATERAL {c.get('LATERAL',0):2d} "
          f"({100*c.get('LATERAL',0)/t:4.1f}%)")

# --- validacion: los botes muertos deben concentrarse tras un OUT o un ganador
print("\n--- validacion: frames de botes muertos respecto al golpe previo ---")
deltas = []
for k, (idx, _, _) in enumerate(botes):
    if vivos[k]:
        continue
    previo = botes[k - 1][0] if k > 0 else -1
    anteriores = [g for g in golpes if previo < g < idx]
    if anteriores:
        deltas.append(idx - anteriores[-1])
if deltas:
    deltas.sort()
    print(f"  botes muertos con golpe previo lejano: n={len(deltas)}, "
          f"mediana {deltas[len(deltas)//2]} frames tras el golpe")
