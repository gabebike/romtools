"""altura_vs_z.py - Cuanto sube la pelota en cada profundidad, original y clon.

Sirve para juzgar el SAQUE.  El saque se contacta detras de la linea de fondo y
despues la pelota avanza sobre la pista aun muy alta, de modo que su altura en
z = +8, +6, +4... es observable y no depende de que la sombra la tape el
servidor (que solo pasa en z muy cercano al fondo).

Si el original contactara el saque a 2,85 m como el clon, en la banda z = +6 a
+10 veriamos alturas de 45-50 px.  Lo que se mide aqui es si las ve.
"""

from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                "smash-tennis-py"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from src.render.camera import z_de_y_original          # noqa: E402

SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida")
PX_M = 16.411


def serie_original() -> tuple[np.ndarray, np.ndarray]:
    a = np.loadtxt(os.path.join(SALIDA, "fisica_original.csv"),
                   delimiter=",", skiprows=1)
    pel, som, pan_y = a[:, 2], a[:, 3], a[:, 5]
    m = (np.isfinite(pel) & np.isfinite(som)
         & (pel >= 0) & (pel <= 223) & (som >= 0) & (som <= 223))
    h = som - pel - 0.5
    z = np.array([z_de_y_original(float(v - p)) if np.isfinite(v)
                  and np.isfinite(p) else np.nan
                  for v, p in zip(som, pan_y)])
    m &= h >= 3.5
    return z[m], h[m]


def serie_clon() -> tuple[np.ndarray, np.ndarray]:
    """Se recalcula del propio simulador para no depender de ningun CSV."""
    from src.sim import court
    from src.sim.match import Partido
    from src.render.camera import Camera
    cam = Camera(256, 224)
    p = Partido(0, False, "night", 2, None, 1234)
    zs, hs = [], []
    for _f in range(2400):
        p.update(1 / 60.0)
        b = p.ball.ball
        _sx, sy_b, _e = cam.proyectar_y(b.x, b.z, b.y)
        _sx, sy_s, _e = cam.proyectar(b.x, b.z)
        if not (0 <= sy_b <= 223 and 0 <= sy_s <= 223):
            continue
        h = sy_s - sy_b
        if h < 3.5:
            continue
        z = cam.z_de_y(sy_s)      # ojo: sy_s es fila de ventana, no de referencia
        if abs(z) >= court.BASELINE_HALF:
            continue
        zs.append(z)
        hs.append(h)
    return np.array(zs), np.array(hs)


def tabla(nom: str, z: np.ndarray, h: np.ndarray) -> None:
    print(f"{nom}: {len(h)} frames")
    print(f"   {'z (m)':>16}  {'n':>5}  {'mediana':>7}  {'p95':>6}  "
          f"{'max':>6}  {'max m':>6}")
    bordes = np.arange(-12, 13, 2)
    for a, b in zip(bordes[:-1], bordes[1:]):
        s = (z >= a) & (z < b)
        n = int(s.sum())
        if n == 0:
            print(f"   {a:5.0f} .. {b:5.0f}   {n:5d}  "
                  f"{'-':>7}  {'-':>6}  {'-':>6}  {'-':>6}")
            continue
        hh = h[s]
        print(f"   {a:5.0f} .. {b:5.0f}   {n:5d}  {np.median(hh):7.1f}  "
              f"{np.percentile(hh, 95):6.1f}  {hh.max():6.1f}  "
              f"{hh.max() / PX_M:6.2f}")
    print()


def main() -> None:
    zo, ho = serie_original()
    zc, hc = serie_clon()
    tabla("ORIGINAL", zo, ho)
    tabla("CLON", zc, hc)
    # la banda del saque: la pelota aun sobre su propio campo
    for nom, z, h in (("ORIGINAL", zo, ho), ("CLON", zc, hc)):
        s = (z >= 4) & (z < 12)
        if s.sum():
            print(f"{nom}  banda z=+4..+12 (el saque saliendo): {int(s.sum())} "
                  f"frames, max {h[s].max():.1f} px = "
                  f"{h[s].max() / PX_M:.2f} m")


if __name__ == "__main__":
    main()
