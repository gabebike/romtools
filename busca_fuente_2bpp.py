# busca_fuente_2bpp.py - Busca los glifos de "FINAL SET" en ROM codificados
# como tiles 2bpp SNES (plano0 = blanco|sombra, plano1 = sombra = blanco +1x).
from pathlib import Path
import numpy as np

c = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
rom = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\mprobe\smash.sfc").read_bytes()

raw = (c / "scr_llam.bin").read_bytes()
buf = np.frombuffer(raw, dtype="<u4").reshape(239, 256)
FB = np.dstack([(buf >> 16) & 0xFF, (buf >> 8) & 0xFF, buf & 0xFF]).astype(np.int16)
r, g, b = FB[:, :, 0], FB[:, :, 1], FB[:, :, 2]
WHITE = (r > 170) & (g > 170) & (b > 170)
RED = (r >= 20) & (r <= 90) & (g <= 45) & (b <= 45)

seg = [(67, 78), (81, 85), (88, 104), (105, 117), (120, 132),
       (146, 158), (161, 172), (175, 189)]
nom = ["F", "I", "N", "A", "L", "S", "E", "T"]
Y0 = 182


def empaqueta_2bpp(planes):
    """planes: lista de 2 arrays (p0,p1); salida: bytes intercalados por fila."""
    out = []
    h = planes[0].shape[0]
    for y in range(h):
        v0 = v1 = 0
        for x in range(planes[0].shape[1]):
            v0 = (v0 << 1) | int(planes[0][y, x])
            v1 = (v1 << 1) | int(planes[1][y, x])
        w = (planes[0].shape[1] + 7) // 8
        out.append(v0.to_bytes(w, "big") + v1.to_bytes(w, "big"))
    return b"".join(out)


def buscar(patron):
    res = []
    k = rom.find(patron)
    while k >= 0:
        res.append(k)
        if len(res) >= 5:
            break
        k = rom.find(patron, k + 1)
    return res


print("== glifos con sombra en ROM (2bpp) ==")
for (x0, x1), nm in zip(seg, nom):
    sub = WHITE[Y0:Y0 + 16, x0:x1]
    filas = np.where(sub.any(axis=1))[0]
    bmp = sub[filas.min():filas.max() + 1]
    cols = np.where(bmp.any(axis=0))[0]
    bmp = bmp[:, cols.min():cols.max() + 1]
    if bmp.shape[0] > 15:
        bmp = bmp[:15]
    # sombra: desplazar blanco +1 en x (comprobar contra RED real)
    sombra = np.zeros_like(bmp)
    sombra[:, 1:] = bmp[:, :-1]
    p0 = bmp | sombra   # blanco + sombra en plano0 (color>=1)
    p1 = sombra         # sombra en plano1 (color=3)
    patron = empaqueta_2bpp([p0, p1])
    hits = buscar(patron)
    # variante sin sombra (1bpp puro ya probado); variante solo blanco en p0
    patron_w = empaqueta_2bpp([bmp, np.zeros_like(bmp)])
    hits_w = buscar(patron_w)
    print(f"  {nm}: 2bpp{'@' + ','.join('0x%06X' % h for h in hits) if hits else ' NO'}"
          f" | blanco-only{'@' + ','.join('0x%06X' % h for h in hits_w) if hits_w else ' NO'}")
