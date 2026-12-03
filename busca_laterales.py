"""Busca botes LATERAL (muertos) mas proximos al borde de celda 0:
x16 apenas > 400 o apenas < 112 con y16 en [168,344). Imprime frame,
x16, y16 y verifica que existe el PNG para inspeccion visual de la zona
(linea blanca vs alley vs marron) respecto al borde de la rejilla.
"""
from pathlib import Path
import struct

T3 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin")
REJ = Path(r"R:\Documents\Mesen2\LuaScriptData\vuelca_rejilla\rejilla.bin").read_bytes()[:4096]
PNGS = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3")
REC3 = 1092
FL, FC = 168, 344

d3 = T3.read_bytes()
n3 = len(d3) // REC3
cand = []
for i in range(n3):
    off = i * REC3
    fr = struct.unpack_from("<I", d3, off)[0]
    w = off + 4
    x16 = d3[w + (0x142B - 0x1000)] | (d3[w + (0x142C - 0x1000)] << 8)
    y16 = d3[w + (0x142F - 0x1000)] | (d3[w + (0x1430 - 0x1000)] << 8)
    if y16 >= FL and y16 < FC and x16 < 512:
        v = REJ[(y16 // 8) * 64 + (x16 // 8)]
        if v != 0:
            dist = x16 - 400 if x16 >= 400 else (112 - x16 if x16 < 112 else 0)
            cand.append((dist, fr, x16, y16, v))

cand.sort()
print("botes LATERAL mas cerca del borde (dist en x16 unidades de x16=400 / 112):")
print(" dist  frame    x16   y16  celda  png")
for dist, fr, x16, y16, v in cand[:15]:
    hay = (PNGS / f"b_{fr:06d}.png").exists()
    print(f" {dist:4d} {fr:7d}  {x16:4d} {y16:4d}   {v:3d}   {'si' if hay else 'NO'}")
