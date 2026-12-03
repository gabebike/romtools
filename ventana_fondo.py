"""Muestra TODOS los botes de traza3 y todos los contactos con el suelo
detectados por vz en traza2 alrededor de varios FONDO, para saber si el
PRIMER aterrizaje (el OUT real, antes de la pared) quedo registrado.

Salida por ventana de frames: eventos de contacto (dvz>64, z<16) y
entradas de traza3, con x16/y16 y clase.
"""
from pathlib import Path
import struct

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
T3 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin")
REJ = Path(r"R:\Documents\Mesen2\LuaScriptData\vuelca_rejilla\rejilla.bin").read_bytes()[:4096]
REC2, REC3 = 1093, 1092
FL, FC = 168, 344
VENTANAS = [(6700, 6860), (58600, 58760), (42900, 43060), (62500, 62700)]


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
frames2 = [struct.unpack_from("<I", d2, i * REC2)[0] for i in range(n2)]

vz = [0] * n2
zint = [0] * n2
x16s = [0] * n2
y16s = [0] * n2
for i in range(n2):
    w = i * REC2 + 4
    vz[i] = s16(d2, w + 0x426)
    zint[i] = d2[w + 0x433]
    x16s[i] = d2[w + 0x42B] | (d2[w + 0x42C] << 8)
    y16s[i] = d2[w + 0x42F] | (d2[w + 0x430] << 8)

contactos = [i for i in range(1, n2) if vz[i] - vz[i - 1] > 64 and zint[i] < 16]
set_contactos = set(contactos)

d3 = T3.read_bytes()
n3 = len(d3) // REC3
traza3 = {}
for i in range(n3):
    off = i * REC3
    fr = struct.unpack_from("<I", d3, off)[0]
    w = off + 4
    x16 = d3[w + (0x142B - 0x1000)] | (d3[w + (0x142C - 0x1000)] << 8)
    y16 = d3[w + (0x142F - 0x1000)] | (d3[w + (0x1430 - 0x1000)] << 8)
    traza3[fr] = (x16, y16)

for a, b in VENTANAS:
    print(f"\n=== frames {a}..{b} ===")
    print(" frame | contacto_suelo | traza3  x16  y16  clase")
    for i in range(n2):
        fr = frames2[i]
        if fr < a or fr > b:
            continue
        contacto = "  SI" if i in set_contactos else "    "
        t = traza3.get(fr)
        if contacto == "    " and t is None:
            continue
        if t:
            x16, y16 = t
            print(f" {fr:5d} | {contacto}         |  SI   {x16:4d} {y16:4d}  {clasifica(x16, y16)}")
        else:
            print(f" {fr:5d} | {contacto}         |  no  {x16s[i]:4d} {y16s[i]:4d}  "
                  f"{clasifica(x16s[i], y16s[i])}  (propia)")
