"""Cuantos puntos acaba el ROM y con que ritmo.

Cuenta en traza2 (100.000 frames = 1667 s, frame a frame) los eventos de
SAQUE (vy 0 -> >=400, el arranque medido) = inicio de punto, y los golpes
reales (volteos de vy no-pared).  Da puntos/minuto y golpes por punto para
comparar con nuestro clon.

Tambien, en traza3 (962 botes), separa los botes que fueron devueltos de
los que no (el siguiente bote llega sin golpe en medio = doble bote o bola
muerta) y mira DONDE aterriza el bote que acaba el punto: profundo,
esquina, centro.
"""
from __future__ import annotations

import collections
import struct
from pathlib import Path

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
T3 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin")
REJ = Path(r"R:\Documents\Mesen2\LuaScriptData\vuelca_rejilla\rejilla.bin").read_bytes()[:4096]
REC2, REC3 = 1093, 1092
PARED_Y0, PARED_Y1 = 103, 120
UMBRAL_VY, REPOSO, ARRANQUE = 4, 60, 400
FONDO_LEJANO, FONDO_CERCANO = 168, 344


def s16(b, o):
    v = b[o] | (b[o + 1] << 8)
    return v - 65536 if v & 0x8000 else v


def es_pared(a, b, y16):
    if not PARED_Y0 <= y16 <= PARED_Y1:
        return False
    if (a < 0) == (b < 0):
        return False
    r = abs(b) / abs(a) if a else 9.9
    return 0.33 <= r <= 0.55


# ---------------- traza2: ritmo de puntos ----------------
d2 = T2.read_bytes()
n2 = len(d2) // REC2
vy = [s16(d2, i * REC2 + 4 + 0x422) for i in range(n2)]
y16s = [d2[i * REC2 + 4 + 0x42F] | (d2[i * REC2 + 4 + 0x430] << 8)
        for i in range(n2)]
frames = [struct.unpack_from("<I", d2, i * REC2)[0] for i in range(n2)]

saques, golpes = [], []
for i in range(1, n2):
    a, b = vy[i - 1], vy[i]
    if a != 0 and b != 0 and (a < 0) != (b < 0):
        if abs(a) + abs(b) >= UMBRAL_VY and not es_pared(a, b, y16s[i]):
            golpes.append(i)
    elif abs(a) <= REPOSO and abs(b) >= ARRANQUE and not es_pared(a, b, y16s[i]):
        saques.append(i)

dur_s = (frames[-1] - frames[0]) / 60.0
print(f"traza2: {n2} frames = {dur_s:.0f} s ({dur_s/60:.1f} min)")
print(f"  saques (arranque vy 0->400): {len(saques)}")
print(f"  golpes reales (volteos):     {len(golpes)}")
print(f"  => puntos/min ~ {len(saques)/(dur_s/60):.2f}   "
      f"golpes/punto ~ {len(golpes)/max(1,len(saques)):.1f}")

# intervalos entre saques = duracion de los puntos
if len(saques) > 1:
    iv = sorted(frames[saques[i + 1]] - frames[saques[i]]
                for i in range(len(saques) - 1))
    print(f"  duracion de punto (frames): p10 {iv[len(iv)//10]} "
          f"med {iv[len(iv)//2]} p90 {iv[9*len(iv)//10]}")

# ---------------- traza3: el bote que acaba el punto ----------------
d3 = T3.read_bytes()
n3 = len(d3) // REC3
botes = []
for i in range(n3):
    off = i * REC3
    fr = struct.unpack_from("<I", d3, off)[0]
    w = off + 4
    x16 = d3[w + (0x142B - 0x1000)] | (d3[w + (0x142C - 0x1000)] << 8)
    y16 = d3[w + (0x142F - 0x1000)] | (d3[w + (0x1430 - 0x1000)] << 8)
    botes.append((fr, x16, y16))

# golpes en el intervalo de traza3 (mismo filtro que landings_rom sobre
# traza2; aqui no hay vy, usamos la marca de golpe de traza2 si el frame
# cae dentro): approximar con los frames de traza2
setg = set(golpes) | set(saques)
idx2 = {frames[i]: i for i in range(n2)}

dev = []
for k in range(len(botes) - 1):
    f0, f1 = botes[k][0], botes[k + 1][0]
    i0, i1 = idx2.get(f0), idx2.get(f1)
    if i0 is None or i1 is None:
        continue
    hubo = any(g in setg for g in range(i0 + 1, i1 + 1))
    dev.append((k, hubo))

n_dev = sum(1 for _, h in dev if h)
print(f"\ntraza3: {len(botes)} botes, {n_dev} devueltos, "
      f"{len(dev)-n_dev} sin devolucion (fin de punto)")

# donde aterriza el bote NO devuelto (el que acaba el punto)
print("\nbotes que acaban el punto (no devueltos):")
clases = collections.Counter()
for k, h in dev:
    if h:
        continue
    fr, x16, y16 = botes[k]
    if y16 >= 512:
        c = "FONDO"
    elif x16 >= 512:
        c = "LATERAL"
    else:
        v = REJ[(y16 // 8) * 64 + (x16 // 8)]
        if v == 0:
            c = "IN"
        elif y16 < FONDO_LEJANO or y16 >= FONDO_CERCANO:
            c = "FONDO"
        else:
            c = "LATERAL"
    clases[c] += 1
tot = sum(clases.values())
for c in ("IN", "FONDO", "LATERAL"):
    print(f"  {c:8s} {clases.get(c,0):3d}  ({100*clases.get(c,0)/max(1,tot):.1f}%)")

# y los devueltos, para la referencia
clases2 = collections.Counter()
for k, h in dev:
    if not h:
        continue
    fr, x16, y16 = botes[k]
    if y16 >= 512:
        c = "FONDO"
    elif x16 >= 512:
        c = "LATERAL"
    else:
        v = REJ[(y16 // 8) * 64 + (x16 // 8)]
        if v == 0:
            c = "IN"
        elif y16 < FONDO_LEJANO or y16 >= FONDO_CERCANO:
            c = "FONDO"
        else:
            c = "LATERAL"
    clases2[c] += 1
tot2 = sum(clases2.values())
print("\nbotes devueltos (sigue el rally):")
for c in ("IN", "FONDO", "LATERAL"):
    print(f"  {c:8s} {clases2.get(c,0):3d}  ({100*clases2.get(c,0)/max(1,tot2):.1f}%)")

# --- LOS QUE ACABAN PUNTO, separados en:
#   L = aterrizaje de un golpe (hay golpe antes)  -> el tiro que decidio
#   D = sin golpe antes (la bola muerta sigue rebotando)
set_pre = set()
for k in range(1, len(botes)):
    i0, i1 = idx2.get(botes[k - 1][0]), idx2.get(botes[k][0])
    if i0 is None or i1 is None:
        continue
    if any(g in setg for g in range(i0 + 1, i1 + 1)):
        set_pre.add(k)

clasesL = collections.Counter()
clasesD = collections.Counter()
for k, h in dev:
    if h:
        continue
    fr, x16, y16 = botes[k]
    if y16 >= 512:
        c = "FONDO"
    elif x16 >= 512:
        c = "LATERAL"
    else:
        v = REJ[(y16 // 8) * 64 + (x16 // 8)]
        if v == 0:
            c = "IN"
        elif y16 < FONDO_LEJANO or y16 >= FONDO_CERCANO:
            c = "FONDO"
        else:
            c = "LATERAL"
    (clasesL if k in set_pre else clasesD)[c] += 1

print("\nno devueltos, separados por si hay golpe antes:")
for nom, cl in (("L (aterrizaje de golpe)", clasesL),
                ("D (bola muerta rebotando)", clasesD)):
    t = sum(cl.values())
    print(f"  {nom}: n={t}")
    for c in ("IN", "FONDO", "LATERAL"):
        print(f"      {c:8s} {cl.get(c,0):3d}  ({100*cl.get(c,0)/max(1,t):.1f}%)")
