# busca_fuente_rom.py - Busca los glifos de "FINAL SET" en la ROM con strides
# de fila, offsets de bit y orden LSB/MSB flexibles, ademas de invertido.
from pathlib import Path
import numpy as np

c = Path(r"R:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
rom = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\mprobe\smash.sfc").read_bytes()

raw = (c / "scr_llam.bin").read_bytes()
buf = np.frombuffer(raw, dtype="<u4").reshape(239, 256)
FB = np.dstack([(buf >> 16) & 0xFF, (buf >> 8) & 0xFF, buf & 0xFF]).astype(np.int16)
r, g, b = FB[:, :, 0], FB[:, :, 1], FB[:, :, 2]
WHITE = (r > 170) & (g > 170) & (b > 170)

seg = [(67, 78), (81, 85), (88, 104), (105, 117), (120, 132),
       (146, 158), (161, 172), (175, 189)]
Y0 = 182
glyphs = []
for (x0, x1) in seg:
    sub = WHITE[Y0:Y0 + 16, x0:x1]
    filas = np.where(sub.any(axis=1))[0]
    bmp = sub[filas.min():filas.max() + 1]          # recorta filas vacias
    glyphs.append((x0, bmp))
    print(f"glyph x={x0} {bmp.shape[1]}x{bmp.shape[0]} tinta={int(bmp.sum())}")


def empaqueta(bmp, stride, shift, lsb_first):
    """Empaqueta cada fila en `stride` bytes con desplazamiento de bit `shift`
    (bit position del primer pixel, 0 = LSB)."""
    out = []
    for row in bmp:
        v = 0
        for xi, px in enumerate(row):
            if px:
                pos = shift + xi if lsb_first else stride * 8 - 1 - (shift + xi)
                if 0 <= pos < stride * 8:
                    v |= 1 << pos
        out.append(v.to_bytes(stride, "big"))
    return out


def buscar(bmp, filas_patron):
    """busca consecuencia de filas en rom; devuelve [(offset,stride,shift,lsb)]"""
    h, w = bmp.shape
    res = []
    for stride in (1, 2, 3, 4):
        if stride * 8 < w:
            continue
        for shift in range(0, stride * 8 - w + 1):
            for lsb in (False, True):
                for reverse in (False, True):
                    filas = filas_patron if not reverse else filas_patron[::-1]
                    paq = empaqueta(filas, stride, shift, lsb)
                    patron = b"".join(paq)
                    if patron == b"\x00" * len(patron):
                        continue
                    k = rom.find(patron)
                    while k >= 0:
                        res.append((k, stride, shift, lsb, reverse))
                        if len(res) >= 4:
                            return res
                        k = rom.find(patron, k + 1)
    return res


print("\n== busqueda flexible (todas las filas consecutivas) ==")
for (x, bmp) in glyphs:
    hits = buscar(bmp, bmp)
    if hits:
        print(f"  x={x}: " + ", ".join(
            f"0x{k:06X} stride{s} shift{sh} {'lsb' if l else 'msb'}"
            f"{' rev' if rv else ''}" for k, s, sh, l, rv in hits))
    else:
        # prueba recortando 1 fila arriba/abajo (fuente sin borde)
        found = False
        for drop in ((1, 0), (0, 1), (1, 1)):
            sub = bmp[drop[0]:bmp.shape[0] - drop[1]]
            h2 = buscar(sub, sub)
            if h2:
                print(f"  x={x} (trim {drop}): " + ", ".join(
                    f"0x{k:06X} stride{s} shift{sh} {'lsb' if l else 'msb'}"
                    f"{' rev' if rv else ''}" for k, s, sh, l, rv in h2))
                found = True
                break
        if not found:
            print(f"  x={x}: NO")
