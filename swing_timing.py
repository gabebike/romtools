"""swing_timing.py - LOS MOVIMIENTOS AL GOLPEAR, MEDIDOS FRAME A FRAME.

El pedido es «observar los movimientos al golpear».  Con las secuencias
`m7probe/t` y `m7probe/q` no hace falta volcar OAM: la pose del jugador se
ve en su propia caja de color.  Una sentada quieta mide 11-28 px de ancho;
cuando el jugador estira el brazo o se tira a bucear, la caja crece (en
`q328` paso de 21 a 40 px de ancho de un frame al siguiente).

Para cada uno de los 11 golpes medidos en `hitbox.csv` se imprime, relativo
al frame del contacto `t`:

    - el ancho, el alto y los pixeles de la caja del jugador
    - la fila de los pies (su z), que dice si se mueve o se estira
    - si la pose es la de pie (<=28 px) o estirada (>28 px)

Y se resumen tres tiempos que son los que interesan de un swing:

    anticipacion   frames desde que la caja se ensancha hasta el contacto
    contacto       el frame de la inversion de vz
    recuperacion   frames desde el contacto hasta que vuelve a la caja base

Salida por pantalla.
"""

from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import hitbox as H                              # noqa: E402

ANTES = 18
DESPUES = 25


def main() -> None:
    a = np.loadtxt(os.path.join(H.SALIDA, "hitbox.csv"), delimiter=",",
                   skiprows=1)
    if a.ndim == 1:
        a = a.reshape(1, -1)

    for r in a:
        fc = int(r[0])
        sec = "t" if r[1] < 0.5 else "q"
        lado = int(r[2])
        print(f"\n=== golpe {sec}{fc}  lado {lado}  d = {r[8]:.2f} m ===")
        print("   f    rel   ancho  alto   px   pies  pose")
        filas = []
        for f in range(max(1, fc - ANTES), fc + DESPUES + 1):
            img = np.asarray(Image.open(
                os.path.join(H.M7, f"{sec}{f:05d}.png")).convert("RGB"))
            cerca, lejos, cxc, cxl = H.jugadores_frame(img)
            caja = cerca if lado == 0 else lejos
            mar = "  <<< CONTACTO" if f == fc else ""
            if caja is None:
                print(f"{f:6d} {f-fc:+5d}   (sin caja){mar}")
                filas.append((f, np.nan, np.nan, np.nan, np.nan))
                continue
            x0, y0, x1, y1, n = caja
            w, h = x1 - x0, y1 - y0
            pose = "estirada" if w > 28 else ("larga" if w > 24 else "de pie")
            print(f"{f:6d} {f-fc:+5d} {w:6d} {h:5d} {n:5d} {y1:6d}  "
                  f"{pose}{mar}")
            filas.append((f, w, h, n, y1))

        base = np.nanmedian([w for f, w, h, n, y1 in filas if f < fc - 6])
        if np.isfinite(base):
            # anticipacion: primer frame, antes del contacto, con el ancho
            # 4 px por encima de la base de pie
            ant = [f for f, w, h, n, y1 in filas
                   if f <= fc and np.isfinite(w) and w >= base + 4]
            rec = [f for f, w, h, n, y1 in filas
                   if f >= fc and np.isfinite(w) and w <= base + 2]
            print(f"  base de pie = {base:.0f} px de ancho")
            if ant:
                print(f"  anticipacion: el brazo se estira en f{ant[0]}, "
                      f"{fc - ant[0]} frames ANTES del contacto")
            if rec:
                print(f"  recuperacion: la caja vuelve a la base en "
                      f"f{rec[0]}, {rec[0] - fc} frames DESPUES")


if __name__ == "__main__":
    main()
