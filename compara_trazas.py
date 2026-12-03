"""1) ¿traza2.bin y traza3.bin son la misma ejecucion?
   2) separa los 962 botes en rebotones reales (vz_post>0) y paradas (vz_post=0)
   3) histograma de fila (y16-128) solo para rebotones reales."""
import struct
from pathlib import Path

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
T3 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin")
REG2, REG3 = 4 + 1088 + 1, 4 + 1088
W0 = 0x1000
O_X, O_XH = 0x142B - W0, 0x142C - W0
O_Y, O_YH = 0x142F - W0, 0x1430 - W0
O_Z = 0x1433 - W0
O_VX, O_VY, O_VZ = 0x141E - W0, 0x1422 - W0, 0x1426 - W0

d2, d3 = T2.read_bytes(), T3.read_bytes()
n2 = len(d2) // REG2
n3 = len(d3) // REG3
print(f"traza2 {n2} rec (cada frame)  traza3 {n3} rec (solo botes)")

# traza3: alinear sus botes con los de traza2 por frame
p3 = {}
for i in range(n3):
    off = i * REG3
    fr = struct.unpack_from("<I", d3, off)[0]
    p3[fr] = d3[off + 4: off + 4 + 1088]

# botes de traza2 separados por vz_post
reales, paradas = [], []
for i in range(n2 - 1):
    off = i * REG2
    fr = struct.unpack_from("<I", d2, off)[0]
    w = d2[off + 4: off + 4 + 1088]
    vz = struct.unpack_from("<h", w, O_VZ)[0]
    off2 = (i + 1) * REG2
    w2 = d2[off2 + 4: off2 + 4 + 1088]
    vz2 = struct.unpack_from("<h", w2, O_VZ)[0]
    if vz < 0 <= vz2:
        y16 = (w2[O_YH] << 8) | w2[O_Y]
        z = w2[O_Z]
        x16 = (w2[O_XH] << 8) | w2[O_X]
        reg = (fr + 1, y16, x16, z, vz2)
        (reales if vz2 > 0 else paradas).append(reg)

# ¿mismo run? comparar los frames de bote de traza3 con traza2
frames3 = set(p3)
frames2 = {r[0] for r in reales} | {r[0] for r in paradas}
print(f"botes traza2 {len(frames2)}  botes traza3 {len(frames3)}  "
      f"comunes {len(frames2 & frames3)}")
iguales = distintos = 0
ejemplos = []
for fr in sorted(frames2 & frames3):
    i = fr - 2149
    w2 = d2[i * REG2 + 4: i * REG2 + 4 + 1088]
    w3 = p3[fr]
    if w2 == w3:
        iguales += 1
    else:
        distintos += 1
        if len(ejemplos) < 5:
            difs = [hex(W0 + k) for k in range(1088) if w2[k] != w3[k]]
            ejemplos.append((fr, difs[:8]))
print(f"WRAM en botes comunes: {iguales} identicos / {distintos} distintos")
for e in ejemplos:
    print("   ", e)

print(f"\nbotes reales (vz_post>0): {len(reales)}   paradas (vz_post=0): {len(paradas)}")

import collections
for titulo, lst in (("REALES", reales), ("PARADAS", paradas)):
    hist = collections.Counter((y // 16) * 16 for _, y, _, _, _ in lst)
    print(f"\n{titulo} por y16 (fila = y16-128):")
    for k in sorted(hist):
        print(f"  y16 {k:3d}-{k+15:3d} (fila {k-128:4d}..{k+15-128:4d}): {hist[k]:3d}")

# primeras paradas para inspeccion
print("\nparadas (primeras 10):")
for p in paradas[:10]:
    print(f"   fr {p[0]} y16={p[1]} x16={p[2]} z={p[3]}")
