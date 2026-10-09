"""pelota_en_juego.py - La pelota EN JUEGO, separada de la que esta muerta.

`comparar_fisica.py` proyectaba la pelota de la replica sin mirar si estaba en
juego, y eso mezcla dos cosas:

  - la pelota en juego (la que hay que comparar con la del original)
  - la pelota fuera de servicio, volando despues de un punto, que se va de
    pantalla y no significa nada

El original TAMBIEN dibuja la pelota muerta (se le ve rodando 86 frames seguidos
en t00119..t00204), pero nunca se sale de la pantalla.  Aquí se desglosa por
`in_play` para ver de donde salen los 167 frames fuera de pantalla y cuanto
pesa cada caso en la altura.
"""

from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                "smash-tennis-py"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from src.sim.match import Partido            # noqa: E402
from src.render.camera import Camera         # noqa: E402

SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida")
DT = 1 / 60.0
H_MIN = 3.5


def nuestra(n: int) -> np.ndarray:
    """(n, 7): frame, pel_x, pel_y, sombra_y, in_play, ball_x, ball_z."""
    cache = os.path.join(SALIDA, "en_juego_nuestra.csv")
    if os.path.exists(cache):
        d = np.loadtxt(cache, delimiter=",", skiprows=1)
        if len(d) >= n:
            return d[:n]
    cam = Camera(256, 224)
    p = Partido(0, False, "night", 2, None, 1234)
    out = np.full((n, 7), np.nan)
    for f in range(n):
        p.update(DT)
        b = p.ball.ball
        sx_s, sy_s, _ = cam.proyectar(b.x, b.z)
        sx_b, sy_b, _ = cam.proyectar_y(b.x, b.z, b.y)
        out[f] = (f + 1, sx_b, sy_b, sy_s,
                  1.0 if p.ball.ball.in_play else 0.0, b.x, b.z)
    os.makedirs(SALIDA, exist_ok=True)
    with open(cache, "w", encoding="utf-8") as fh:
        fh.write("frame,pel_x,pel_y,sombra_y,in_play,x_m,z_m\n")
        for r in out:
            fh.write(",".join("nan" if np.isnan(v) else f"{v:.4f}" for v in r)
                     + "\n")
    return out


def resumen(nom: str, a: np.ndarray, sesgo: float, con_in_play: bool) -> None:
    frame, pel_x, pel_y, som_y = a[:, 0], a[:, 1], a[:, 2], a[:, 3]
    m = np.isfinite(pel_y) & np.isfinite(som_y)
    if con_in_play:
        m &= a[:, 4] > 0.5
    fuera_x = m & ((pel_x < 0) | (pel_x > 255))
    fuera_y = m & ((pel_y < 0) | (pel_y > 223))
    alt = (som_y - pel_y - sesgo)
    en_pantalla = m & (pel_y >= 0) & (pel_y <= 223) & (som_y >= 0) \
        & (som_y <= 223) & (alt >= H_MIN)
    h = alt[en_pantalla]
    print(f"  {nom}")
    print(f"    frames con pelota+sombra        {int(m.sum()):5d}")
    print(f"    fuera de pantalla  x {int(fuera_x.sum()):4d}   "
          f"y {int(fuera_y.sum()):4d}")
    if len(h) >= 30:
        print(f"    altura px  mediana {np.median(h):5.1f}  "
              f"p95 {np.percentile(h, 95):5.1f}  max {h.max():5.1f}")
        print(f"    altura m   mediana {np.median(h) / 16.411:5.2f}  "
              f"p95 {np.percentile(h, 95) / 16.411:5.2f}  "
              f"max {h.max() / 16.411:5.2f}")
    # la columna de z solo existe en el CSV de la replica (7 columnas); en el
    # del original la 6ª es el paneo vertical y no hay que leerla como z
    z = a[m, 6] if a.shape[1] >= 7 else np.array([])
    if len(z):
        print(f"    z (m)  mediana {np.median(z):5.2f}  "
              f"min {z.min():5.2f}  max {z.max():5.2f}   "
              f"(fondo = -11.89, cerca = +11.89)")


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2400
    print("ORIGINAL (m7probe/t*.png, sin marca de in_play: se mide todo)")
    o = np.loadtxt(os.path.join(SALIDA, "fisica_original.csv"),
                   delimiter=",", skiprows=1)
    resumen("sin filtro", o, -0.5, False)

    print("\nREPLICA (Partido, 0 humanos, noche, semilla 1234)")
    r = nuestra(n)
    resumen("todo lo que se dibuja", r, 0.0, False)
    resumen("SOLO in_play", r, 0.0, True)

    # ¿que frames son los que se salen?
    m = np.isfinite(r[:, 1]) & (r[:, 4] > 0.5)
    px = r[:, 1]
    sel = m & ((px < 0) | (px > 255) | (r[:, 2] < 0) | (r[:, 2] > 223))
    print(f"\n  frames EN JUEGO con la pelota fuera: {int(sel.sum())}")
    if sel.sum():
        fr = r[sel, 0].astype(int)
        print(f"    primeros: {fr[:20].tolist()}")
        print(f"    z en esos frames: min {r[sel, 6].min():.2f} "
              f"max {r[sel, 6].max():.2f}")
        print(f"    x en esos frames: min {r[sel, 5].min():.2f} "
              f"max {r[sel, 5].max():.2f}")


if __name__ == "__main__":
    main()
