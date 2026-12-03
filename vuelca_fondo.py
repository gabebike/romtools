"""Vuelca la trayectoria cruda (frame, x16, y16, z, vx, vy, vz) alrededor
de botes FONDO "vivos" sospechosos y de un IN de control, para determinar
si son ATERRIZAJES de tiro o bien el RESETEO de la pelota tras el punto.

Casos:
  - 51301 (gap 0,  y16=111)  sospechoso de reset
  - 63024 (gap 0,  y16=111)  sospechoso de reset
  - 22653 (gap 2,  y16=113)  sospechoso de reset
  - 37569 (gap 35, y16=346)  posible OUT real por el fondo cercano
  - 2756  IN control
"""
from pathlib import Path
import struct

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
REC2 = 1093


def s16(b, o):
    v = b[o] | (b[o + 1] << 8)
    return v - 65536 if v & 0x8000 else v


d2 = T2.read_bytes()
n2 = len(d2) // REC2
idx2 = {struct.unpack_from("<I", d2, i * REC2)[0]: i for i in range(n2)}


def vuelca(desde, hasta, titulo):
    print(f"\n=== {titulo}  frames {desde}..{hasta} ===")
    print(" frame |  x16  y16   z  |    vx     vy     vz")
    for fr in range(desde, hasta + 1):
        i = idx2.get(fr)
        if i is None:
            continue
        w = i * REC2 + 4
        x16 = d2[w + 0x42B] | (d2[w + 0x42C] << 8)
        y16 = d2[w + 0x42F] | (d2[w + 0x430] << 8)
        z = d2[w + 0x433]
        vx = s16(d2, w + 0x41E)
        vy = s16(d2, w + 0x422)
        vz = s16(d2, w + 0x426)
        marca = ""
        if fr in (51301, 63024, 22653, 37569, 2756):
            marca = "  <-- BOTE"
        print(f" {fr:5d} | {x16:4d} {y16:4d} {z:3d} | {vx:6d} {vy:6d} {vz:6d}{marca}")


vuelca(51285, 51320, "FONDO gap 0 (frame 51301) - ¿reset tras punto?")
vuelca(63010, 63040, "FONDO gap 0 (frame 63024) - ¿reset tras punto?")
vuelca(22640, 22675, "FONDO gap 2 (frame 22653) - ¿reset tras punto?")
vuelca(37540, 37595, "FONDO gap 35 y16=346 (frame 37569) - ¿OUT real?")
vuelca(2735, 2790, "IN control (frame 2756)")
