"""hitbox_descartes.py - Los eventos que hitbox.py DESCARTA, mirados uno a uno.

hitbox.py se queda solo con las inversiones de vz dentro de la linea de fondo
(|z| <= 12.4).  Aqui se desclasifican esos descartes para responder a una
pregunta honesta: ¿se descartan golpes de verdad?

Si un evento descartado tiene al jugador al lado y una distancia del mismo
orden que las aceptadas (0.7..1.6 m), es un golpe filtrado de mas y hay que
subir el corte.  Si sale con el jugador a 5 m o con la pelota en la grada
(z > 15, fuera de la pantalla con paneo 0), es basura de la sombra.

Uso:  python hitbox_descartes.py
"""

from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import hitbox as H                              # noqa: E402
from src.render.camera import Camera            # noqa: E402


def main() -> None:
    cam = Camera(256, 224)
    for sec in ("t", "q"):
        fis = H.medir_fisica(sec)
        n = len(fis)
        frame, pel_x, pel_y, som_y, cens, pan_y = (fis[:, i] for i in range(6))
        z_b = np.full(n, np.nan)
        ok_s = np.isfinite(som_y) & np.isfinite(pan_y)
        z_b[ok_s] = np.array([cam.z_de_y(float(v))
                              for v in som_y[ok_s] - pan_y[ok_s]])
        x_b = np.full(n, np.nan)
        ok_x = ok_s & np.isfinite(pel_x) & np.isfinite(cens)
        if ok_x.any():
            x_b[ok_x] = (pel_x[ok_x] - cens[ok_x]) / np.array(
                [cam.escala_x(float(v)) for v in z_b[ok_x]])
        z_f = z_b.copy()
        valid = np.isfinite(z_f)
        idx = np.nonzero(valid)[0]
        for k in range(len(idx) - 1):
            a, b = idx[k], idx[k + 1]
            if 1 < b - a <= 12:
                for i in range(a + 1, b):
                    z_f[i] = z_b[a] + (i - a) / (b - a) * (z_b[b] - z_b[a])
        jug = H.filtrar_jugadores(
            H.medir_jugadores(sec, cam, cens, pan_y, n))
        jx, jz = jug[:, [0, 3]], jug[:, [1, 4]]

        print(f"\n=== {sec}: eventos DESCARTADOS ===")
        for i in H.eventos_de_z(z_f):
            sgn = 1.0 if z_f[i] > 0 else -1.0
            rango = [k for k in range(max(0, i - 6), min(n, i + 7))
                     if np.isfinite(z_f[k])]
            if not rango:
                continue
            t = max(rango, key=lambda k: sgn * z_f[k])
            if abs(z_f[t]) <= 12.4:
                continue                      # ya esta aceptado
            lado = 0 if sgn > 0 else 1
            mejor = None
            for k in range(max(0, t - 3), min(n, t + 4)):
                if not (np.isfinite(x_b[k]) and np.isfinite(z_b[k])):
                    continue
                if not (np.isfinite(jx[k, lado]) and np.isfinite(jz[k, lado])):
                    continue
                d = float(np.hypot(x_b[k] - jx[k, lado], z_b[k] - jz[k, lado]))
                if mejor is None or d < mejor[0]:
                    mejor = (d, k)
            trazo = " ".join(f"{z_f[k]:+.1f}" if np.isfinite(z_f[k]) else "."
                             for k in range(max(0, t - 5), min(n, t + 6)))
            if mejor is None:
                print(f"  f{int(frame[t]):5d} z_giro {z_f[t]:+6.2f}  "
                      f"sin jugador    z: {trazo}")
            else:
                d, k = mejor
                print(f"  f{int(frame[t]):5d} z_giro {z_f[t]:+6.2f}  "
                      f"lado {lado}  d = {d:5.2f} m  "
                      f"(jug z {jz[k, lado]:+6.2f})  z: {trazo}")


if __name__ == "__main__":
    main()
