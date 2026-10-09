"""swing_strip.py - LAS TIRAS DE ANIMACION DE LOS GOLPES, DEL ROM.

Para cada uno de los 11 golpes medidos en `hitbox.csv` se recorta el jugador
en cada frame de -8 a +16 relativo al contacto, se alinea por su caja (asi el
cuerpo se queda en el mismo sitio y lo que se ve moverse es la POSE), se
escala x4 con NEAREST y se pinta en una tira.  Ademas:

  - marco rojo en el frame del CONTACTO;
  - circulo amarillo donde esta la pelota (medida, no supuesta);
  - debajo, el ancho de la caja, que es la senal discreta de la pose.

Con eso se ve lo que hay que ver: en que frame se levanta el brazo, en que
frame entra la raqueta, cuantos frames dura cada pose (se ven bloques de 4-5
frames: la animacion pasa a 12-15 fps) y como se recupera despues.

Salida: salida/swing_<sec><frame>.png por golpe.
"""

from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import hitbox as H                              # noqa: E402

ANTES, DESPUES = 8, 16
CX, CY, ESC = 44, 60, 4


def main() -> None:
    a = np.loadtxt(os.path.join(H.SALIDA, "hitbox.csv"), delimiter=",",
                   skiprows=1)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    fis = {s: np.loadtxt(os.path.join(H.SALIDA, f"hit_fisica_{s}.csv"),
                         delimiter=",", skiprows=1) for s in ("t", "q")}
    out = []
    for r in a:
        fc = int(r[0])
        sec = "t" if r[1] < 0.5 else "q"
        lado = int(r[2])
        fichas, anchos = [], []
        for f in range(fc - ANTES, fc + DESPUES + 1):
            img = np.asarray(Image.open(
                os.path.join(H.M7, f"{sec}{f:05d}.png")).convert("RGB"))
            cerca, lejos, cxc, cxl = H.jugadores_frame(img)
            caja = cerca if lado == 0 else lejos
            im = Image.fromarray(img)
            d = ImageDraw.Draw(im)
            pel = fis[sec][f - 1]
            if np.isfinite(pel[1]) and np.isfinite(pel[2]):
                d.ellipse([pel[1] - 5, pel[2] - 5, pel[1] + 5, pel[2] + 5],
                          outline=(255, 255, 0), width=1)
            if caja is None:
                rec = Image.new("RGB", (CX, CY), (40, 0, 0))
                anchos.append(-1)
            else:
                x0, y0, x1, y1, n = caja
                anchos.append(x1 - x0)
                cx = (x0 + x1) // 2
                cy = y1 - CY // 2 + 6
                px0 = max(0, min(256 - CX, cx - CX // 2))
                py0 = max(0, min(224 - CY, cy))
                rec = im.crop((px0, py0, px0 + CX, py0 + CY))
            z = rec.resize((CX * ESC, CY * ESC), Image.NEAREST)
            dd = ImageDraw.Draw(z)
            rel = f - fc
            if rel == 0:
                dd.rectangle([0, 0, z.width - 1, z.height - 1],
                             outline=(255, 0, 0), width=3)
            dd.text((4, 4), f"{rel:+d}", fill=(255, 255, 255))
            dd.text((4, 16), f"w{anchos[-1]}", fill=(160, 220, 255))
            fichas.append(z)
        # dos filas de 13: 2288 px de ancho en vez de 4400, que es lo que se
        # puede mirar de una vez
        w, h = fichas[0].size
        por_fila = (len(fichas) + 1) // 2
        filas_n = (len(fichas) + por_fila - 1) // por_fila
        lam = Image.new("RGB", (w * por_fila, (h + 14) * filas_n), (0, 0, 0))
        for i, fi in enumerate(fichas):
            lam.paste(fi, ((i % por_fila) * w, (i // por_fila) * (h + 14)))
        dl = ImageDraw.Draw(lam)
        for fy in range(1, filas_n):
            dl.line([(0, (h + 14) * fy - 2), (lam.width, (h + 14) * fy - 2)],
                    fill=(60, 60, 60))
        dl.text((4, (h + 14) * filas_n - 12),
                f"swing {sec}{fc}  lado {lado}  d={r[8]:.2f} m  "
                f"ancho por frame: {anchos}", fill=(255, 255, 0))
        p = os.path.join(H.SALIDA, f"swing_{sec}{fc}.png")
        lam.save(p)
        out.append((lam, p))
        print(f"  {p}  ({lam.size[0]}x{lam.size[1]})")
    if out:
        W = max(x[0].width for x in out)
        Hh = sum(x[0].height for x in out)
        todo = Image.new("RGB", (W, Hh), (0, 0, 0))
        y = 0
        for lam, _p in out:
            todo.paste(lam, (0, y))
            y += lam.height
        p = os.path.join(H.SALIDA, "swing_todos.png")
        todo.save(p)
        print(f"  {p}  ({W}x{Hh})")


if __name__ == "__main__":
    main()
