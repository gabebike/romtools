# busca_fuente_8.py - La fuente del texto de llamada es de 8 filas escalada
# x1.875 (15 px). Reduce los glifos de "FINAL SET" a 8 filas y los busca en
# ROM (1bpp, filas consecutivas, strides 1-4, LSB/MSB, invertido).
from pathlib import Path
import numpy as np

c = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
rom = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\mprobe\smash.sfc").read_bytes()

raw = (c / "scr_llam.bin").read_bytes()
buf = np.frombuffer(raw, dtype="<u4").reshape(239, 256)
FB = np.dstack([(buf >> 16) & 0xFF, (buf >> 8) & 0xFF, buf & 0xFF]).astype(np.int16)
r, g, b = FB[:, :, 0], FB[:, :, 1], FB[:, :, 2]
WHITE = (r > 170) & (g > 170) & (b > 170)

seg = [(67, 78), (81, 85), (88, 104), (105, 117), (120, 132),
       (146, 158), (161, 172), (175, 189)]
nom = ["F", "I", "N", "A", "L", "S", "E", "T"]
Y0 = 182

# reduce a 8 filas tomando floor(j*15/8)
filas8 = [int(j * 15 / 8) for j in range(8)]

glyphs = []
for (x0, x1), nm in zip(seg, nom):
    sub = WHITE[Y0:Y0 + 16, x0:x1]
    filas = np.where(sub.any(axis=1))[0]
    bmp = sub[filas.min():filas.max() + 1]
    cols = np.where(bmp.any(axis=0))[0]
    bmp = bmp[:, cols.min():cols.max() + 1]
    if bmp.shape[0] > 15:
        bmp = bmp[:15]
    glyphs.append((nm, bmp[filas8, :]))


def empaqueta(bmp, stride, shift, lsb):
    out = []
    for row in bmp:
        v = 0
        for xi, px in enumerate(row):
            if px:
                pos = shift + xi if lsb else stride * 8 - 1 - (shift + xi)
                if 0 <= pos < stride * 8:
                    v |= 1 << pos
        out.append(v.to_bytes(stride, "big"))
    return b"".join(out)


def buscar(patron, maxhits=3):
    res = []
    k = rom.find(patron)
    while k >= 0:
        res.append(k)
        if len(res) >= maxhits:
            break
        k = rom.find(patron, k + 1)
    return res


print("== glifos reducidos a 8 filas ==")
for nm, bmp in glyphs:
    print(f"{nm} {bmp.shape[1]}x8")
    for row in bmp:
        print("   ", "".join("#" if v else "." for v in row))

print("\n== busqueda 1bpp en ROM ==")
for nm, bmp in glyphs:
    w = bmp.shape[1]
    hit = None
    for stride in (1, 2, 3, 4):
        if stride * 8 < w:
            continue
        for shift in range(0, stride * 8 - w + 1):
            for lsb in (False, True):
                for rev in (False, True):
                    pat = empaqueta(bmp if not rev else bmp[::-1], stride, shift, lsb)
                    if pat == b"\x00" * len(pat):
                        continue
                    hs = buscar(pat)
                    if hs:
                        hit = (hs, stride, shift, lsb, rev)
                        break
                if hit:
                    break
            if hit:
                break
        if hit:
            break
    if hit:
        hs, stride, shift, lsb, rev = hit
        print(f"  {nm}: " + ", ".join(f"0x{h:06X}" for h in hs) +
              f" stride{stride} shift{shift} {'lsb' if lsb else 'msb'}"
              f"{' rev' if rev else ''}")
    else:
        print(f"  {nm}: NO")
