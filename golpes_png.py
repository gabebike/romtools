"""golpes_png.py - PINTA LOS GOLPES MEDIDOS PARA VERLOS.

Recoge salida/hitbox.csv y, para cada golpe, recorta la zona del jugador en
el frame original, le pone dos marcas (donde esta la pelota y donde esta el
cuerpo del jugador, ambas proyectadas con la camara del clon + el paneo
medido de ese frame) y las junta todas en una lamina.  Sirve para dos cosas:

  1. comprobar a ojo que las 11 medidas son golpes de verdad (la pelota en
     la raqueta y el jugador al lado), y cazar las que no lo son;
  2. tener documentado como pega el original: pose, alcance y por donde
     entra la pelota.

Salida: salida/golpes.png (lamina), salida/golpe_f<frame>.png (sueltos).
"""
from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                "smash-tennis-py"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from src.render.camera import Camera            # noqa: E402
import fisica_original as FO                    # noqa: E402

M7 = r"R:\Documents\Mesen2\LuaScriptData\m7probe"
SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida")
CX, CY, ESC = 64, 76, 4          # recorte y escala
ROJO = (255, 0, 0)
VERDE = (0, 255, 0)
AMAR = (255, 255, 0)


def frame_path(sec: str, f: int) -> str:
    return os.path.join(M7, f"{sec}{int(f):05d}.png")


def main() -> None:
    cam = Camera(256, 224)
    a = np.loadtxt(os.path.join(SALIDA, "hitbox.csv"), delimiter=",", skiprows=1)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    fis = {s: np.loadtxt(os.path.join(SALIDA, f"hit_fisica_{s}.csv"),
                         delimiter=",", skiprows=1) for s in ("t", "q")}
    fichas = []
    for idx, r in enumerate(a):
        f, sec, lado = int(r[0]), ("t" if r[1] < 0.5 else "q"), int(r[2])
        jx, jz, px, pz = r[3], r[4], r[5], r[6]
        # paneo de ese frame
        fila = fis[sec][f - 1]
        cens = fila[4] if np.isfinite(fila[4]) else 128.0
        pany = fila[5] if np.isfinite(fila[5]) else 0.0
        # pantalla = mundo + paneo (la medicion se hizo despanneando)
        ejx = cens + jx * cam.escala_x(jz)
        ejy = cam.y_de_z(jz) + pany
        epx = cens + px * cam.escala_x(pz)
        epy = cam.y_de_z(pz) + pany

        img = Image.open(frame_path(sec, f)).convert("RGB")
        d = ImageDraw.Draw(img)
        d.ellipse([epx - 4, epy - 4, epx + 4, epy + 4], outline=AMAR, width=1)
        d.ellipse([ejx - 5, ejy - 5, ejx + 5, ejy + 5], outline=ROJO, width=1)
        d.line([ejx, ejy, epx, epy], fill=VERDE, width=1)

        x0 = int(round(ejx)) - CX // 2
        y0 = int(round(ejy)) - CY // 2
        x0 = max(0, min(256 - CX, x0))
        y0 = max(0, min(224 - CY, y0))
        rec = img.crop((x0, y0, x0 + CX, y0 + CY)).resize((CX * ESC, CY * ESC),
                                                          Image.NEAREST)
        dd = ImageDraw.Draw(rec)
        dd.text((3, 3), f"{sec}{f} L{lado} d={r[8]:.2f}", fill=(255, 255, 255))
        rec.save(os.path.join(SALIDA, f"golpe_f{sec}{f}.png"))
        fichas.append(rec)

    if not fichas:
        print("sin golpes")
        return
    n = len(fichas)
    cols = min(6, n)
    filas = (n + cols - 1) // cols
    w, h = fichas[0].size
    lamina = Image.new("RGB", (cols * w, filas * h), (0, 0, 0))
    for i, fi in enumerate(fichas):
        lamina.paste(fi, ((i % cols) * w, (i // cols) * h))
    out = os.path.join(SALIDA, "golpes.png")
    lamina.save(out)
    print(f"{n} golpes en {out}  ({lamina.size[0]}x{lamina.size[1]})")


if __name__ == "__main__":
    main()
