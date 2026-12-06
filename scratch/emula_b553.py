"""Emula $B553 exactamente y lo contrasta con la Vx observada en impactos.

T se usa como divisor de dx<<16; Vx = (dx<<16 // T) >> 8.
Para cada impacto, busca el rango de T que produce la Vx observada y compara
con el T que calcula la formula emulada (usando z del frame y z-Vz).
"""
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
        x=u16(d, w + 0x42A), y=u16(d, w + 0x42E), z=u16(d, w + 0x432),
        id1=u16(d, w + 0x0B8), tx=u16(d, w + 0x0D0),
        ty=u16(d, w + 0x0D2), g1=d[w + 0x128], g2=d[w + 0x12A],
        px=u16(d, w + 0x42A), py=u16(d, w + 0x42E), pz=u16(d, w + 0x432),
    )


def mul8x16(a8, b16):
    """$808B65: ($30 & 0xFF) * $32 (16 bits) -> 24 bits."""
    return (a8 & 0xFF) * (b16 & 0xFFFF)


def div16x8_round(n, div):
    """$808CDF: round(n / div), div 8 bits, n 16 bits."""
    div &= 0xFF
    if div == 0:
        return 0
    q, r = divmod(n & 0xFFFF, div)
    return (q + (1 if r * 2 >= div else 0)) & 0xFFFF


def mul16x16(a, b):
    """$808C70: 16x16 -> 32 bits."""
    return (a & 0xFFFF) * (b & 0xFFFF)


def sqrt_odd(n):
    """$808D73: floor(sqrt(n))+1 (0 -> 1)."""
    k = 0
    x = 1
    while True:
        if x > n:
            return k + 1
        k += 1
        x += 2 * k + 1


def b553(vz, g1, g2, z, use_high_byte=True, full16=False):
    """Emula $B553. Devuelve T.

    use_high_byte: si True usa A tras $808B65 (byte alto del producto);
                   si False usa $35 (producto>>8, 16 bits).
    full16: si True, usa el producto completo 16 bits (como si $808B65
            multiplicara el word $32) en lugar de solo el byte bajo.
    """
    vz &= 0xFFFF
    g1 &= 0xFF
    g2 &= 0xFF
    z &= 0xFFFF
    if vz & 0x8000:
        # rama negativa
        n = mul16x16(z, (g1 << 3) & 0xFFFF)
        lo = n & 0xFFFF
        hi = (n >> 16) & 0xFFFF
        avz = (-vz) & 0xFFFF
        x = (avz * 2 + g1) & 0xFFFF
        n2 = mul16x16(x, x)
        lo = (lo + (n2 & 0xFFFF)) & 0xFFFF
        hi = (hi + (n2 >> 16) + (1 if lo < (n2 & 0xFFFF) else 0)) & 0xFFFF
        val = ((hi << 16) | lo) & 0xFFFFFFFF
        mid = (val >> 8) & 0xFFFF
        s = sqrt_odd(mid)
        v = ((s << 4) - x) & 0xFFFF
        v >>= 1
        t = div16x8_round(v, g1)
        return t
    # rama positiva
    t1 = div16x8_round(vz, g1)
    a = (t1 - 1) & 0xFFFF
    half = (vz >> 1) & 0xFFFF
    if full16:
        prod = (a & 0xFF) * half
    else:
        prod = (a & 0xFF) * (half & 0xFF)
    if use_high_byte:
        add = (prod >> 16) & 0xFFFF
    else:
        add = (prod >> 8) & 0xFFFF
    w = (add + z) & 0xFFFF
    n = mul16x16(w, (g2 << 3) & 0xFFFF)
    lo = (n + g2 * g2) & 0xFFFFFFFF
    mid = (lo >> 8) & 0xFFFF
    s = sqrt_odd(mid)
    v = ((s << 4) - g2) & 0xFFFF
    v >>= 1
    t = div16x8_round(v, g2)
    return (t + t1) & 0xFFFF


def t_range_para_vx(dx, vx):
    """T que dan exactamente esa Vx con la division 32 bits."""
    if dx <= 0 or vx == 0:
        return None
    ok = [t for t in range(1, 400)
          if (((dx << 16) // t) >> 8) == vx]
    if not ok:
        return None
    return min(ok), max(ok)


# detecta impactos: Vz y Vx cambian fuerte entre frames consecutivos
print(f"{'fr':>6} {'dx':>4} {'Vx':>5} {'Trng':>9} {'z':>6} {'Vz':>5}"
      f" {'G':>4} {'T(z)':>5} {'T(z-Vz)':>7}")
n = 0
for fr in range(2150, max(cache) - 1):
    a, b = cache.get(fr), cache.get(fr + 1)
    if not a or not b:
        continue
    dvz = b['vz'] - a['vz']
    dh = abs(b['vx'] - a['vx']) + abs(b['vy'] - a['vy'])
    if not (dvz >= 250 and dh >= 100 and (b['z'] >> 8) >= 6 and b['vz'] > 0):
        continue
    if b['g1'] == 0 or b['g2'] == 0:
        continue
    dx = b['tx'] - (b['x'] >> 8)
    vx = b['vx']
    rng = t_range_para_vx(dx, vx)
    if not rng:
        continue
    z = b['z']
    t1 = b553(b['vz'], b['g1'], b['g2'], z, use_high_byte=True)
    t2 = b553(b['vz'], b['g1'], b['g2'], (z - b['vz']) & 0xFFFF,
              use_high_byte=True)
    print(f"{fr + 1:6d} {dx:4d} {vx:5d} {rng[0]:4d}-{rng[1]:<4d}"
          f" {z:6d} {b['vz']:5d} {b['g1']:2d}/{b['g2']:<2d}"
          f" {t1:5d} {t2:7d}")
    n += 1
    if n >= 40:
        break
print(f"\nimpactos mostrados: {n}")
