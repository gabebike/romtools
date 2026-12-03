"""Nivel golpe: usa traza2 (100.000 frames, la misma corrida que traza3) para
detectar los GOLPES (cambios de vx/vy en vuelo) y separar botes VIVOS
(los que siguen a un golpe = aterrizaje de un tiro) de botes MUERTOS
(la pelota sigue rebotando despues del punto).

Paso 1: verificar que traza3 (962 botes) esta contenida en traza2.
Paso 2: medir como cambian vx/vy/vz en vuelo y en el golpe.
Paso 3: clasificar IN/FONDO/LATERAL solo en botes vivos.
"""
from pathlib import Path
import struct

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
T3 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin")
REJ = Path(r"R:\Documents\Mesen2\LuaScriptData\vuelca_rejilla\rejilla.bin").read_bytes()[:4096]
REC2, REC3 = 1093, 1092

FONDO_LEJANO = 168
FONDO_CERCANO = 344

# offsets dentro del bloque WRAM ($1000..)
O_VX, O_VY, O_VZ = 0x41E, 0x422, 0x426
O_XL, O_XH = 0x42B, 0x42C
O_YL, O_YH = 0x42F, 0x430
O_Z = 0x433


def s16(b, o):
    v = b[o] | (b[o + 1] << 8)
    return v - 65536 if v & 0x8000 else v


def u16(b, o):
    return b[o] | (b[o + 1] << 8)


print("cargando traza2...")
d2 = T2.read_bytes()
n2 = len(d2) // REC2
print(f"  registros: {n2}")

# indice frame -> offset en traza2
idx2 = {}
frames2 = []
for i in range(n2):
    off = i * REC2
    fr = struct.unpack_from("<I", d2, off)[0]
    idx2[fr] = off
    frames2.append(fr)

# --- Paso 1: verificar traza3 dentro de traza2
print("\nPaso 1: verificando traza3 contra traza2...")
d3 = T3.read_bytes()
n3 = len(d3) // REC3
frames3 = []
iguales = 0
for i in range(n3):
    off = i * REC3
    fr = struct.unpack_from("<I", d3, off)[0]
    frames3.append(fr)
    o2 = idx2.get(fr)
    if o2 is None:
        continue
    w3 = d3[off + 4: off + 4 + 1088]
    w2 = d2[o2 + 4: o2 + 4 + 1088]
    if w3 == w2:
        iguales += 1
print(f"  traza3 registros: {n3}; frames presentes en traza2: "
      f"{sum(1 for f in frames3 if f in idx2)}; WRAM identico: {iguales}")

# --- Paso 2: medir deltas de velocidad en traza2
print("\nPaso 2: distribucion de cambios de velocidad entre frames consecutivos")
# extraemos series
vx = [0] * n2
vy = [0] * n2
vz = [0] * n2
x16 = [0] * n2
y16 = [0] * n2
zint = [0] * n2
for i in range(n2):
    w = i * REC2 + 4
    vx[i] = s16(d2, w + O_VX)
    vy[i] = s16(d2, w + O_VY)
    vz[i] = s16(d2, w + O_VZ)
    x16[i] = u16(d2, w + O_XL) if False else (d2[w + O_XL] | (d2[w + O_XH] << 8))
    y16[i] = d2[w + O_YL] | (d2[w + O_YH] << 8)
    zint[i] = d2[w + O_Z]

# cambios de vx/vy
cambios_vx = 0
cambios_vy = 0
cambios_ambos = 0
magnitudes = []
for i in range(1, n2):
    dvx = vx[i] - vx[i - 1]
    dvy = vy[i] - vy[i - 1]
    if dvx or dvy:
        cambios_ambos += 1
        magnitudes.append((abs(dvx), abs(dvy)))
        if dvx:
            cambios_vx += 1
        if dvy:
            cambios_vy += 1
print(f"  frames con vx o vy distintos al frame anterior: {cambios_ambos} / {n2}")
print(f"    con vx cambiada: {cambios_vx}; con vy cambiada: {cambios_vy}")
if magnitudes:
    magnitudes.sort(key=lambda t: -(t[0] + t[1]))
    print(f"    mayores |dvx|,|dvy|: {magnitudes[:10]}")
    # histograma de magnitud total
    import collections
    h = collections.Counter()
    for a, b in magnitudes:
        s = a + b
        h["1-2"] += s <= 2
        h["3-8"] += 3 <= s <= 8
        h["9-32"] += 9 <= s <= 32
        h["33+"] += s >= 33
    print(f"    histograma |dvx|+|dvy|: {dict(h)}")

# cambios de vz (para distinguir golpe vs bote)
print("\n  vz: en vuelo deberia bajar G por frame; el golpe lo cambia de signo")
m_vz = []
for i in range(1, n2):
    dvz = vz[i] - vz[i - 1]
    if abs(dvz) > 64:  # G=32 m/s2 -> ~2 por frame en fijo; umbral generoso
        m_vz.append((i, dvz, zint[i]))
print(f"  frames con |dvz|>64: {len(m_vz)}")
if m_vz:
    import collections
    h = collections.Counter()
    for i, dvz, z in m_vz:
        h["dvz<0" if dvz < 0 else "dvz>0"] += 1
    print(f"    signo de dvz: {dict(h)}")
