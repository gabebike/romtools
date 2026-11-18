# busca_piezas_rom2.py - Piezas 8x8 de "FINAL SET" en ROM, en variantes:
#   a) 2bpp blanco-solo (plano0=blanco, plano1=0) - sombra generada en runtime
#   b) 2bpp con sombra (plano0=blanco|sombra, plano1=sombra)
#   c) 1bpp (8 bytes/fila)
# Cada pieza se recorta de su tile de VRAM segun la mascara de color real.
from pathlib import Path
import numpy as np

c = Path(r"R:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
rom = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\mprobe\smash.sfc").read_bytes()
vram = (c / "vram_llam.bin").read_bytes()
V = np.frombuffer(vram, dtype=np.uint8)


def tile_valores(idx):
    """Devuelve 8x8 con valores 0..3 (2bpp)."""
    off = 0xA000 + idx * 16
    d = V[off:off + 16]
    m = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        lo, hi = d[y * 2], d[y * 2 + 1]
        for x in range(8):
            bit = 7 - x
            m[y, x] = ((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
    return m


def enc_2bpp(m0, m1):
    out = bytearray()
    for y in range(8):
        lo = hi = 0
        for x in range(8):
            bit = 7 - x
            lo |= int(m0[y, x]) << bit
            hi |= int(m1[y, x]) << bit
        out += bytes([lo, hi])
    return bytes(out)


def enc_1bpp(m):
    out = bytearray()
    for y in range(8):
        v = 0
        for x in range(8):
            v |= int(m[y, x]) << (7 - x)
        out.append(v)
    return bytes(out)


usados = [122, 124, 125, 159, 174, 176, 189, 194, 195, 196, 204, 205, 206, 207,
          221, 222, 227, 228, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252]


def buscar(pat, maxhits=3):
    res = []
    k = rom.find(pat)
    while k >= 0:
        res.append(k)
        if len(res) >= maxhits:
            break
        k = rom.find(pat, k + 1)
    return res


print("== piezas de tiles en ROM (blanco-solo / con-sombra / 1bpp) ==")
encuentros = {}
for idx in usados:
    m = tile_valores(idx)
    if not m.any():
        continue
    blanco = (m == 1)
    sombra = (m == 3)
    # a) blanco-solo 2bpp
    pa = enc_2bpp(blanco.astype(np.uint8), np.zeros((8, 8), np.uint8))
    ha = buscar(pa)
    # b) con sombra tal cual
    pb = bytes(V[0xA000 + idx * 16: 0xA000 + idx * 16 + 16])
    hb = [] if pb == pa else buscar(pb)
    # c) 1bpp del blanco
    pc = enc_1bpp(blanco.astype(np.uint8))
    hc = buscar(pc)
    línea = f"  tile{idx:3d}: "
    línea += f"blanco2bpp@{','.join('0x%x' % h for h in ha) if ha else 'NO'}  "
    línea += f"sombra2bpp@{','.join('0x%x' % h for h in hb) if hb else 'NO'}  "
    línea += f"1bpp@{','.join('0x%x' % h for h in hc) if hc else 'NO'}"
    print(línea)
    if ha:
        encuentros[idx] = ha[0]
    elif hb:
        encuentros[idx] = hb[0]
    elif hc:
        encuentros[idx] = ("1bpp", hc[0])

print(f"\n{len(encuentros)}/{len(usados)} piezas halladas")
if encuentros:
    # ¿son consecutivas? (orden de la fuente en ROM)
    print("\n== posiciones relativas ==")
    for idx in sorted(encuentros, key=lambda i: str(encuentros[i])):
        e = encuentros[idx]
        print(f"  tile{idx:3d}: {e if isinstance(e, tuple) else hex(e)}")
