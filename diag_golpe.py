"""Diagnostico: que senal separa GOLPE de BOTE?

- En vuelo vx/vy son constantes (K_mag=0, C_D=0) => un cambio de vx/vy = GOLPE.
- Pregunta: ¿el BOTE tambien cambia vx/vy? (si no, vx/vy es el detector limpio)
- Mide solape entre: eventos de subida de vz (bote/golpe) y cambios de vx/vy.
"""
from pathlib import Path
import collections

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
REC2 = 1093


def s16(b, o):
    v = b[o] | (b[o + 1] << 8)
    return v - 65536 if v & 0x8000 else v


d2 = T2.read_bytes()
n2 = len(d2) // REC2
print(f"registros: {n2}")

vx = [0] * n2
vy = [0] * n2
vz = [0] * n2
zint = [0] * n2
for i in range(n2):
    w = i * REC2 + 4
    vx[i] = s16(d2, w + 0x41E)
    vy[i] = s16(d2, w + 0x422)
    vz[i] = s16(d2, w + 0x426)
    zint[i] = d2[w + 0x433]

# eventos
ev_vz = {i for i in range(1, n2) if vz[i] - vz[i - 1] > 64}
ev_xy = {}
for i in range(1, n2):
    s = abs(vx[i] - vx[i - 1]) + abs(vy[i] - vy[i - 1])
    if s:
        ev_xy[i] = s

print(f"eventos subida vz: {len(ev_vz)}")
print(f"eventos cambio vx/vy: {len(ev_xy)}")

# ¿los botes (z<16 en subida de vz) cambian vx/vy?
botes = {i for i in ev_vz if zint[i] < 16}
golpes_z = {i for i in ev_vz if zint[i] >= 16}
print(f"  subidas vz con z<16 (bote): {len(botes)}; con z>=16: {len(golpes_z)}")

en_bote = [ev_xy[i] for i in botes if i in ev_xy]
fuera = [ev_xy[i] for i in ev_xy if i not in botes]
print(f"\nentre los {len(botes)} botes: {len(en_bote)} cambian vx/vy")
if en_bote:
    print(f"  magnitudes |dvx|+|dvy| en bote: min {min(en_bote)} med {sorted(en_bote)[len(en_bote)//2]} max {max(en_bote)}")
print(f"entre los {len(ev_xy)-len(en_bote)} cambios vx/vy NO en bote: "
      f"min {min(fuera)} med {sorted(fuera)[len(fuera)//2]} max {max(fuera)}")

# histograma de magnitudes separando bote / no-bote
def hist(vals):
    h = collections.Counter()
    for s in vals:
        if s <= 8:
            h["<=8"] += 1
        elif s <= 32:
            h["9-32"] += 1
        elif s <= 128:
            h["33-128"] += 1
        elif s <= 512:
            h["129-512"] += 1
        else:
            h[">512"] += 1
    return dict(h)

print(f"  hist en bote:   {hist(en_bote)}")
print(f"  hist no bote:   {hist(fuera)}")

# ¿los cambios de vx/vy grandes coinciden con z alto (golpe en el aire)?
print("\nmagnitud de vx/vy vs z en el momento del cambio:")
grupos = collections.Counter()
for i, s in ev_xy.items():
    z = zint[i]
    grupos[(("z<16" if z < 16 else "z>=16"), ("s<=32" if s <= 32 else "s>32"))] += 1
for k in sorted(grupos):
    print(f"  {k}: {grupos[k]}")
