"""Correlaciona las transiciones de texto de textos.log con los 962 botes de
traza3, para ver si cada texto (veredicto IN/OUT) sigue a un bote.

- botes: frames con marca de bote en traza3 (formato 1092 B: <u32 frame>+1088 WRAM)
- textos: frame + hash + blancos + PNG de textos.log
"""
from pathlib import Path
import struct

TRAZA = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin")
TEXTOS = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\textos.log")
REG = 1092

# --- botes: detecta el flanco de la marca de bote $14C6/$14C8 (offset 0x4C6/0x4C8
#     dentro del rango $1000..$1440 -> offset 0x4C6-0x1000 no vale; usar z y vx/vz).
#     Mas robusto: bote = z cruza por 0 con vz<0. z = $1432/$1433 (frac, entero).
def u16(b, o):
    return b[o] | (b[o + 1] << 8)


def s16(b, o):
    v = u16(b, o)
    return v - 65536 if v & 0x8000 else v


data = TRAZA.read_bytes()
n = len(data) // REG
print(f"registros traza3: {n}")

# offsets relativos al inicio del bloque WRAM ($1000)
Z_FRAC = 0x1432 - 0x1000   # $1432
Z_INT = 0x1433 - 0x1000    # $1433 (entero, signo)
VZ = 0x1426 - 0x1000       # vz s16

botes = []
prev_z = None
for i in range(n):
    off = i * REG
    frame = struct.unpack_from("<I", data, off)[0]
    w = off + 4
    z_int = s16(data, w + Z_INT)
    # z entero en 8.8? z_int es la parte alta; bote cuando cruza 0 hacia arriba
    if prev_z is not None and prev_z > 0 and z_int <= 0:
        vz = s16(data, w + VZ)
        if vz < 0:  # cayendo
            botes.append(frame)
    prev_z = z_int

print(f"botes detectados por cruce de z: {len(botes)}")

# --- textos
textos = []
for linea in TEXTOS.read_text(encoding="utf-8", errors="replace").splitlines():
    if not linea.startswith("frame="):
        continue
    p = dict(x.split("=") for x in linea.split() if "=" in x)
    textos.append((int(p["frame"]), p.get("hash"), int(p.get("blancos", 0))))

print(f"transiciones de texto: {len(textos)}")

# --- correlacion: para cada texto, bote mas reciente previo (ventana 120 f)
print("\nframe_texto  hash          blancos  bote_previo  delta  PNG")
cerca = 0
for f, h, bl in textos:
    prevs = [b for b in botes if b <= f]
    bp = prevs[-1] if prevs else None
    delta = (f - bp) if bp is not None else None
    marca = ""
    if delta is not None and 0 <= delta <= 120:
        marca = "  <== cerca"
        cerca += 1
    if f >= 2149:
        print(f"{f:>10}  {h:>13}  {bl:>6}  {str(bp):>10}  {str(delta):>5}{marca}")

print(f"\ntextos con bote previo en <=120 frames: {cerca}/{len(textos)}")
