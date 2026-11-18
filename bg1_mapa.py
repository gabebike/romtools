"""Renderiza BG1 como mapa completo probando ancho 32 y 64 y busca la ventana.

La tilemap de 32x32 (256x256) repetida explica la imagen en cuadrantes: se
prueban ambos anchos y se busca el recorte 256x224 que mejor encaje con el
frame real del emulador.
"""
from pathlib import Path

import numpy as np
from PIL import Image

CPP = Path(r"R:\Documents\Mesen2\LuaScriptData\vram_diff")
SAL = Path(r"R:\Documents\Proyecto predeterminado\romtools\demo")
FR = 2750
CHR, MAP = 0x0000, 0x3000


def cgram(fr):
    return np.frombuffer((CPP / f"cgram_f{fr:05d}.bin").read_bytes(), dtype="<u2")


def rgb_arr(cg):
    r = (cg & 31).astype(np.int32); g = ((cg >> 5) & 31).astype(np.int32)
    b = ((cg >> 10) & 31).astype(np.int32)
    return np.stack([np.minimum(255, r * 8 + r // 4),
                     np.minimum(255, g * 8 + g // 4),
                     np.minimum(255, b * 8 + b // 4)], axis=1).astype(np.uint8)


def tiles4(vram, base, n=1024):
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


def mapa(vram, cg, TAB, ancho):
    n = ancho * ancho
    lo = vram[MAP * 2:MAP * 2 + n * 2:2].astype(np.int32)
    hi = vram[MAP * 2 + 1:MAP * 2 + n * 2:2].astype(np.int32)
    ent = lo | (hi << 8)
    img = np.zeros((ancho * 8, ancho * 8, 3), dtype=np.uint8)
    for k in range(n):
        e = int(ent[k]); t, pal = e & 0x3FF, (e >> 10) & 7
        hf, vf = (e >> 14) & 1, (e >> 15) & 1
        px = TAB[t]
        if hf:
            px = px[:, ::-1]
        if vf:
            px = px[::-1, :]
        ty, tx = divmod(k, ancho)
        img[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = cg[pal * 16 + px]
    return img


def main():
    vram = np.frombuffer((CPP / f"vram_f{FR:05d}.bin").read_bytes(), dtype=np.uint8)
    cg = rgb_arr(cgram(FR))
    TAB = tiles4(vram, CHR * 2)
    real = np.asarray(Image.open(CPP / f"f{FR:05d}.png").convert("RGB"), dtype=np.int16)
    real = np.asarray(Image.fromarray(real.astype(np.uint8)).resize((256, 224), Image.NEAREST),
                      dtype=np.int16)

    for ancho in (32, 64):
        img = mapa(vram, cg, TAB, ancho)
        Image.fromarray(img).save(SAL / f"bg1_mapa{ancho}_{FR}.png")
        mejor = None
        for oy in range(0, img.shape[0] - 224 + 1):
            for ox in range(0, img.shape[1] - 256 + 1):
                sub = img[oy:oy + 224, ox:ox + 256].astype(np.int16)
                d = int((np.abs(sub - real).sum(axis=2) > 24).sum())
                if mejor is None or d < mejor[0]:
                    mejor = (d, ox, oy)
        d, ox, oy = mejor
        print(f"ancho {ancho}: mejor ventana ({ox},{oy}) -> {d} px distintos "
              f"({100 * d / (256 * 224):.1f} %)")
        Image.fromarray(img[oy:oy + 224, ox:ox + 256]).save(
            SAL / f"bg1_ventana{ancho}_{FR}.png")


if __name__ == "__main__":
    main()
