"""Exporta sprites reales del ROM (VRAM + CGRAM) a PNG, con transparencia.

- Hoja de contactos de los tiles 0x400-0x5FF con la paleta 8 (la del balón),
  para identificar efectos y objetos.
- Balón (tile $0482) y sombra (tile $0483) con sus colores exactos.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

CPP = Path(r"R:\Documents\Mesen2\LuaScriptData\vram_diff")
SAL = Path(r"R:\Documents\Proyecto predeterminado\romtools\extraidos")
FR = 2749


def cgram(fr):
    b = (CPP / f"cgram_f{fr:05d}.bin").read_bytes()
    return np.frombuffer(b, dtype="<u2")


def a_rgb(c15):
    r = (c15 & 31) << 3
    g = ((c15 >> 5) & 31) << 3
    b = ((c15 >> 10) & 31) << 3
    return (min(255, r + r // 31), min(255, g + g // 31), min(255, b + b // 31))


def tile(vram, idx):
    """8x8 índices de color (4bpp, formato SNES: palabras entrelazadas)"""
    off = idx * 32
    out = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        p0, p1 = vram[off + y * 2], vram[off + y * 2 + 1]
        p2, p3 = vram[off + 16 + y * 2], vram[off + 16 + y * 2 + 1]
        for x in range(8):
            bit = 7 - x
            out[y, x] = (((p0 >> bit) & 1) | (((p1 >> bit) & 1) << 1)
                         | (((p2 >> bit) & 1) << 2) | (((p3 >> bit) & 1) << 3))
    return out


def render(vram, cg, idx, pal, fondo=None):
    t = tile(vram, idx)
    im = np.zeros((8, 8, 4), dtype=np.uint8)
    for y in range(8):
        for x in range(8):
            c = int(t[y, x])
            if c == 0:
                if fondo is None:
                    continue
                im[y, x] = (*fondo, 255)
            else:
                im[y, x] = (*a_rgb(int(cg[pal * 16 + c])), 255)
    return im


def main():
    SAL.mkdir(parents=True, exist_ok=True)
    vram = np.frombuffer((CPP / f"vram_f{FR:05d}.bin").read_bytes(), dtype=np.uint8)
    cg = cgram(FR)

    # hoja de contactos: 32x16 tiles de 0x400 a 0x5FF, paleta 8
    X0, X1 = 0x400, 0x600
    cols, filas = 32, 16
    hoja = np.zeros((filas * 10, cols * 10, 4), dtype=np.uint8)
    hoja[:, :, 3] = 255
    hoja[:, :, :3] = 40
    for k, idx in enumerate(range(X0, X1)):
        cx, cy = (k % cols) * 10, (k // cols) * 10
        hoja[cy:cy + 8, cx:cx + 8] = render(vram, cg, idx, 8, fondo=(70, 70, 80))
    Image.fromarray(hoja).resize((cols * 10 * 4, filas * 10 * 4), Image.NEAREST).save(
        SAL / "hoja_obj_pal8.png")
    print(f"hoja de contactos: {SAL / 'hoja_obj_pal8.png'}")

    # balón y sombra sueltos, ampliados
    for nombre, idx, pal in (("balon", 0x482, 8), ("sombra", 0x483, 8)):
        im = render(vram, cg, idx, pal)
        ys, xs = np.nonzero(im[:, :, 3])
        if len(xs) == 0:
            print(f"{nombre}: tile vacío")
            continue
        rec = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        Image.fromarray(rec).resize((rec.shape[1] * 12, rec.shape[0] * 12), Image.NEAREST).save(
            SAL / f"{nombre}.png")
        colores = sorted({tuple(int(v) for v in rec[y, x, :3])
                          for y in range(rec.shape[0]) for x in range(rec.shape[1])})
        print(f"{nombre}: tile ${idx:04X} {rec.shape[1]}x{rec.shape[0]} colores {colores}")

    # volcado de la entrada de objeto del balón para dejarlo documentado
    datos = {
        "frame": FR,
        "balon": {"tile_vram": "0x482", "tile_oam": 130, "paleta": 8, "color": 14,
                  "forma": [[0, 0], [0, 0], [1, 1, 1, 1], [1, 1, 1, 1],
                            [1, 1, 1, 1], [1, 1, 1, 1], [0, 0], [0, 0]]},
        "sombra": {"tile_vram": "0x483", "tile_oam": 131, "paleta": 8},
    }
    (SAL / "objetos.json").write_text(json.dumps(datos, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
