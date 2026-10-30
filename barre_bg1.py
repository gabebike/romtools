"""Barre direcciones de tilemap y de chr hasta encontrar la que dibuja la cancha.

No se confia en la config de getState (viene de otra partida): se prueban todas
las bases de tilemap y de chr y se puntua cada combinacion contra el frame real
del emulador, a 1/4 de resolucion y con busqueda de ventana.
"""
from pathlib import Path

import numpy as np
from PIL import Image

CPP = Path(r"K:\Documents\Mesen2\LuaScriptData\vram_diff")
SAL = Path(r"K:\Documents\Proyecto predeterminado\romtools\demo")
FR = 2750


def rgb_arr(cg):
    r = (cg & 31).astype(np.int32); g = ((cg >> 5) & 31).astype(np.int32)
    b = ((cg >> 10) & 31).astype(np.int32)
    return np.stack([np.minimum(255, r * 8 + r // 4),
                     np.minimum(255, g * 8 + g // 4),
                     np.minimum(255, b * 8 + b // 4)], axis=1).astype(np.uint8)


def tabla(vram, base, n=1024):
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


def render(vram, cgr, TAB, mapb, ancho, grande=False):
    n = ancho * ancho
    if mapb + n * 2 > len(vram):
        return None
    lo = vram[mapb:mapb + n * 2:2].astype(np.int32)
    hi = vram[mapb + 1:mapb + n * 2:2].astype(np.int32)
    ent = lo | (hi << 8)
    t = ent & 0x3FF
    pal = (ent >> 10) & 7
    hf = (ent >> 14) & 1
    vf = (ent >> 15) & 1
    if grande:
        # 16x16: cuadrantes t, t+1, t+16, t+17
        c00 = TAB[t]
        c01 = TAB[np.minimum(t + 1, 1023)]
        c10 = TAB[np.minimum(t + 16, 1023)]
        c11 = TAB[np.minimum(t + 17, 1023)]
        arriba = np.concatenate([c00, c01], axis=2)      # (n,8,16)
        abajo = np.concatenate([c10, c11], axis=2)
        px = np.concatenate([arriba, abajo], axis=1)     # (n,16,16)
    else:
        px = TAB[t]                                      # (n,8,8)
    tw = px.shape[1]
    px = np.where(hf[:, None, None] == 1, px[:, :, ::-1], px)
    px = np.where(vf[:, None, None] == 1, px[:, ::-1, :], px)
    col = cgr[pal[:, None, None] * 16 + px]               # (n,tw,tw,3)
    img = col.reshape(ancho, ancho, tw, tw, 3).transpose(0, 2, 1, 3, 4)
    return img.reshape(ancho * tw, ancho * tw, 3)


def main():
    vram = np.frombuffer((CPP / f"vram_f{FR:05d}.bin").read_bytes(), dtype=np.uint8)
    cg = np.frombuffer((CPP / f"cgram_f{FR:05d}.bin").read_bytes(), dtype="<u2")
    cgr = rgb_arr(cg)
    real = np.asarray(Image.open(CPP / f"f{FR:05d}.png").convert("RGB"), dtype=np.int16)
    real = np.asarray(Image.fromarray(real.astype(np.uint8)).resize((256, 224), Image.NEAREST),
                      dtype=np.int16)
    rs = real[::4, ::4]                            # 56x64

    mejor = []
    for chrb in range(0x0000, 0x10000, 0x2000):
        TAB = tabla(vram, chrb)
        for mapb in range(0x0000, 0x8000, 0x400):
            for ancho in (16, 32, 64):
                for grande in (False, True):
                    img = render(vram, cgr, TAB, mapb, ancho, grande)
                    if img is None or img.shape[0] < 224 or img.shape[1] < 256:
                        continue
                    best = None
                    paso = 4
                    for oy in range(0, img.shape[0] - 224 + 1, 4):
                        for ox in range(0, img.shape[1] - 256 + 1, paso):
                            sub = img[oy:oy + 224:4, ox:ox + 256:4].astype(np.int16)
                            if sub.shape != rs.shape:
                                continue
                            d = int((np.abs(sub - rs).sum(axis=2) > 36).sum())
                            if best is None or d < best[0]:
                                best = (d, ox, oy)
                    if best:
                        mejor.append((best[0], chrb, mapb, ancho, grande,
                                      best[1], best[2]))
    mejor.sort()
    print("mejores combinaciones (costo, chr, mapa, ancho, grande, ox, oy):")
    for m in mejor[:12]:
        print("  ", m)
    d, chrb, mapb, ancho, grande, ox, oy = mejor[0]
    TAB = tabla(vram, chrb)
    img = render(vram, cgr, TAB, mapb, ancho, grande)
    Image.fromarray(img[oy:oy + 224, ox:ox + 256]).save(SAL / "bg1_ganadora.png")
    Image.fromarray(img).save(SAL / "bg1_ganadora_mapa.png")


if __name__ == "__main__":
    main()
