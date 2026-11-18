"""Busca la configuracion exacta de BG1 probando combinaciones y puntuando.

Se prueba: ancho de mapa (32/64), base de chr, y scroll.  La combinacion
correcta es la que menos pixeles difiere del frame real del emulador.
"""
from pathlib import Path

import numpy as np
from PIL import Image

CPP = Path(r"R:\Documents\Mesen2\LuaScriptData\vram_diff")
SAL = Path(r"R:\Documents\Proyecto predeterminado\romtools\demo")
FR = 2750
W, H = 256, 224


def cgram():
    return np.frombuffer((CPP / f"cgram_f{FR:05d}.bin").read_bytes(), dtype="<u2")


def tiles4(vram, base, n=1024):
    """tabla (n,8,8) de indices de color, 4bpp SNES"""
    out = np.zeros((n, 8, 8), dtype=np.uint8)
    for t in range(n):
        off = base + t * 32
        if off + 32 > len(vram):
            break
        for y in range(8):
            p0 = int(vram[off + y * 2]); p1 = int(vram[off + y * 2 + 1])
            p2 = int(vram[off + 16 + y * 2]); p3 = int(vram[off + 16 + y * 2 + 1])
            for x in range(8):
                b = 7 - x
                out[t, y, x] = (((p0 >> b) & 1) | (((p1 >> b) & 1) << 1)
                                | (((p2 >> b) & 1) << 2) | (((p3 >> b) & 1) << 3))
    return out


def rgb_arr(cg):
    r = (cg & 31).astype(np.int32)
    g = ((cg >> 5) & 31).astype(np.int32)
    b = ((cg >> 10) & 31).astype(np.int32)
    r = np.minimum(255, r * 8 + r // 4)
    g = np.minimum(255, g * 8 + g // 4)
    b = np.minimum(255, b * 8 + b // 4)
    return np.stack([r, g, b], axis=1).astype(np.uint8)


def render(vram, TAB, MAPB, ancho, hs, vs):
    mask = ancho - 1
    xs = (np.arange(W) + hs)
    ys = (np.arange(H) + vs)
    tx = (xs >> 3) & mask
    ty = (ys >> 3) & mask
    px = xs & 7
    py = ys & 7
    ent = (vram[MAPB + (ty[:, None] * ancho + tx[None, :]) * 2].astype(np.int32)
           | (vram[MAPB + (ty[:, None] * ancho + tx[None, :]) * 2 + 1].astype(np.int32) << 8))
    t = ent & 0x3FF
    pal = (ent >> 10) & 7
    hf = (ent >> 14) & 1
    vf = (ent >> 15) & 1
    pxx = np.where(hf == 1, 7 - px[None, :], px[None, :])
    pyy = np.where(vf == 1, 7 - py[:, None], py[:, None])
    idx = TAB[t, pyy, pxx]
    return rgb_arr(cg)[pal * 16 + idx]


def main():
    vram = np.frombuffer((CPP / f"vram_f{FR:05d}.bin").read_bytes(), dtype=np.uint8)
    real = np.asarray(Image.open(CPP / f"f{FR:05d}.png").convert("RGB"), dtype=np.int16)
    real = np.asarray(Image.fromarray(real.astype(np.uint8)).resize((W, H), Image.NEAREST),
                      dtype=np.int16)

    global cg
    cg = cgram()
    mejor = None
    for base in (0x0000, 0x2000, 0x4000, 0x6000):
        TAB = tiles4(vram, base)
        for ancho, mapw in ((32, 0x3000), (64, 0x3000), (32, 0x2000), (64, 0x2000)):
            for hs in (0, 128):
                for vs in (0, 128):
                    im = render(vram, TAB, mapw * 2, ancho, hs, vs).astype(np.int16)
                    d = int((np.abs(im - real).sum(axis=2) > 24).sum())
                    if mejor is None or d < mejor[0]:
                        mejor = (d, base, mapw, ancho, hs, vs, im)
                    if d < 20000:
                        print(f"  chr {base:#06x} mapa {mapw:#06x} {ancho}w "
                              f"scroll ({hs},{vs}): {d} px distintos")
    d, base, mapw, ancho, hs, vs, im = mejor
    print(f"\nMEJOR: chr {base:#06x} mapa {mapw:#06x} ancho {ancho} "
          f"scroll ({hs},{vs}) -> {d} px distintos "
          f"({100 * d / (W * H):.1f} %)")
    Image.fromarray(im.astype(np.uint8)).save(SAL / "bg1_mejor.png")
    # guardar la config para el exportador
    (SAL / "bg1_config.txt").write_text(
        f"chr={base:#06x}\nmap={mapw:#06x}\nancho={ancho}\nhs={hs}\nvs={vs}\n")


if __name__ == "__main__":
    main()
