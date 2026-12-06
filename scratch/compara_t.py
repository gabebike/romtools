"""Compara T implicito en Vx = diff*256/T con el tiempo de vuelo simulado."""
from __future__ import annotations

import struct
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
REC = 1093
d = T2.read_bytes()


def s16(b, o):
    v = b[o] | (b[o + 1] << 8)
    return v - 0x10000 if v & 0x8000 else v


def u16(b, o):
    return b[o] | (b[o + 1] << 8)


cache = {}
for i in range(len(d) // REC):
    o = i * REC
    fr = struct.unpack_from("<I", d, o)[0]
    w = o + 4
    cache[fr] = dict(
        vx=s16(d, w + 0x41E), vy=s16(d, w + 0x422), vz=s16(d, w + 0x426),
        x=u16(d, w + 0x42A), z=u16(d, w + 0x432),
        id1=u16(d, w + 0x0B8), tx1=u16(d, w + 0x0D0),
        tx2=u16(d, w + 0x100), py1=u16(d, w + 0x02F),
        dir1=u16(d, w + 0x06E), fl1=u16(d, w + 0x094),
    )


def tiempo_vuelo(vz, z, g1, g2, tope=400):
    t = 0
    while z > 0 and t < tope:
        t += 1
        if vz >= 0:
            vz -= g1
        else:
            vz -= g2
        z += vz
    return t


# impactos estrictos con caida limpia hasta z=0 sin otro golpe
print(f"{'fr':>6} {'id':>3} {'Vx':>5} {'diff':>5} {'T_inv':>6} {'T_sim':>6}"
      f" {'Vz':>4} {'z':>5} {'G1':>3} {'G2':>3}")
for fr in range(2150, max(cache) - 1):
    a, b = cache.get(fr), cache.get(fr + 1)
    if not a or not b:
        continue
    dvz = b['vz'] - a['vz']
    dh = abs(b['vx'] - a['vx']) + abs(b['vy'] - a['vy'])
    if not (dvz >= 250 and dh >= 100 and (a['z'] >> 8) >= 6):
        continue
    # simula desde b hasta z=0; exige que no haya otro impacto antes
    t = 0
    vz = b['vz']
    z = b['z']
    ok = True
    while z > 0 and t < 400:
        t += 1
        nxt = cache.get(fr + 1 + t)
        if not nxt:
            ok = False
            break
        if abs(nxt['vx'] - b['vx']) + abs(nxt['vy'] - b['vy']) > 300:
            ok = False
            break
        # gravedad desconocida: prueba 32/19 y 41/41 no sirve; estima del salto
        if vz >= 0:
            vz -= 32
        else:
            vz -= 19
        z += vz
    if not ok or t >= 400:
        continue
    diff = b['tx1'] - (b['x'] >> 8)
    t_inv = diff * 256 / b['vx'] if b['vx'] else 0
    print(f"{fr + 1:6d} {b['id1']:3d} {b['vx']:5d} {diff:5d}"
          f" {t_inv:6.1f} {t:6d} {b['vz']:4d} {b['z']:5d}")
