# -*- coding: utf-8 -*-
"""Monta una lamina con las poses candidatas a reaccion de punto.

Filas: ciclo ESPERA medido (cerca y lejos) y los hashes de los ciclos
ALTERNATIVOS vistos en las ventanas muertas tras un rally (tras_punto.py).

USO:  python monta_poses_punto.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

SAL = Path(__file__).parent / "salida" / "anim"
POSES = SAL / "poses"

GRUPOS = [
    ("ESPERA cerca", ["079446f592dc", "7e09ce42c314", "4ce8354f8455"]),
    ("ESPERA lejos", ["7b4bec330bc0", "31028afacec3", "2acc96157e33"]),
    ("F1 cerca w5108/9826",
     ["c26096b11413", "aaeec5206e53", "188e75ccbb01", "18a796205f1b",
      "0297ce5f76b8"]),
    ("F2 cerca w20360+",
     ["027b6805f1a2", "9a0fe3784631", "5c9aa5606b74", "ad70c946d450",
      "9e8073a47991", "9de19db80ca8"]),
    ("F3 lejos w20360", ["80edda7ba510", "8f8e757e22d6", "c26096b11413"]),
    ("F4 lejos w10518/12206",
     ["c2d5ad33a043", "b74d72d76477", "86d24adef7b6", "b37809834dc1",
      "d6f32858d380", "46f7dce4b4d8", "efd5d05e17fc", "268383ace25f"]),
    ("F6 cerca w12206",
     ["296ace678da4", "bdb6b66a53a3", "530f6468e813", "c437975bf8ad",
      "236de162098a", "b0aaf39b9537", "771cedd16919"]),
    ("prep saque", ["34d3a422e145", "e8bbd039fdcc"]),
]


def main():
    celd = 64
    filas = len(GRUPOS)
    maxc = max(len(h) for _, h in GRUPOS)
    ancho = 150 + maxc * celd
    lam = Image.new("RGB", (ancho, filas * celd), (24, 24, 32))
    dr = ImageDraw.Draw(lam)
    for i, (nom, hs) in enumerate(GRUPOS):
        y = i * celd
        dr.text((4, y + 4), nom, fill=(255, 255, 0))
        for j, h in enumerate(hs):
            p = POSES / ("p%s.png" % h)
            if not p.exists():
                dr.text((152 + j * celd, y + 24), "FALTA", fill=(255, 0, 0))
                continue
            im = Image.open(p).convert("RGBA")
            tam = "%dx%d" % im.size
            # escalar a la celda manteniendo tamano
            esc = min((celd - 8) / im.width, (celd - 8) / im.height)
            im = im.resize((max(1, int(im.width * esc)),
                            max(1, int(im.height * esc))), Image.NEAREST)
            fondo = Image.new("RGBA", (celd - 4, celd - 4), (60, 60, 70, 255))
            fondo.alpha_composite(im, ((fondo.width - im.width) // 2,
                                       (fondo.height - im.height) // 2))
            lam.paste(fondo.convert("RGB"), (150 + j * celd, y + 2))
            dr.text((150 + j * celd, y + celd - 10), tam, fill=(0, 255, 0))
    out = SAL / "poses_punto.png"
    lam = lam.resize((lam.width * 3, lam.height * 3), Image.NEAREST)
    lam.save(out)
    print("escrito:", out)


if __name__ == "__main__":
    main()
