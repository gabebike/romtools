#!/usr/bin/env python3
"""Que hace la camara del clon despues de aplicar las medidas de pan_ajuste.

Comprueba las cinco cosas que se midieron en el original:

  1. el signo: la camara SIGUE a la pelota (pan con el signo contrario al
     descentramiento), no huye de ella;
  2. la zona muerta lateral: hasta 87 px del centro no se mueve;
  3. el tope lateral: +-12 px, nunca mas;
  4. la ley vertical: 0 px en z=9.775, -17,9 px en z=11.885, -31 topado;
  5. el tope vertical: nunca por debajo de -31 ni por encima de +2.

Uso:
    python pan_verifica.py
"""

from __future__ import annotations

import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "..", "smash-tennis-py"))

from src.render.camera import Camera          # noqa: E402


def estabiliza(cam: Camera, bx: float, bz: float, n: int = 400) -> tuple:
    for _ in range(n):
        cam.sigue_pelota(bx, bz)
    return cam.pan_x, cam.pan_y


def main() -> int:
    cam = Camera(256, 224)
    fallos = 0

    def comprueba(que: str, ok: bool, detalle: str) -> None:
        nonlocal fallos
        print(f"  [{'OK ' if ok else 'FALLO'}] {que}: {detalle}")
        if not ok:
            fallos += 1

    print("camara: cx=%.1f  rect=%s  X_BORDE=%.3f (%.1f px)" % (
        cam.cx, cam.rect, cam.X_BORDE, cam.X_BORDE * cam.rect[2] / 2.0))

    # 1. el signo -------------------------------------------------------
    print("\n1) SIGNO: la camara tiene que seguir a la pelota")
    for bx, lado in ((-6.0, "izquierda"), (6.0, "derecha")):
        cam = Camera(256, 224)
        px, _ = estabiliza(cam, bx, 0.0)
        # con la pelota a la izquierda el paneo tiene que ser positivo
        esperado = 1.0 if bx < 0 else -1.0
        comprueba(f"pelota x={bx:+.1f} ({lado})",
                  px * esperado > 0 and abs(px) > 5.0,
                  f"pan_x={px:+.2f}  (signo {'bien' if px * esperado > 0 else 'MAL'}, "
                  f"deberia ser {'+' if esperado > 0 else '-'})")

    # 2. zona muerta lateral --------------------------------------------
    print("\n2) ZONA MUERTA LATERAL: 87 px del centro")
    cam = Camera(256, 224)
    bordes = (cam.rect[2] / 2.0) * cam.X_BORDE
    # una pelota justo en el borde, en metros: x = 87 px / escala
    esc = cam.escala_x(0.0)
    x_borde_m = bordes / esc
    cam = Camera(256, 224)
    px_in, _ = estabiliza(cam, x_borde_m * 0.95, 0.0)
    cam = Camera(256, 224)
    px_out, _ = estabiliza(cam, x_borde_m * 1.4, 0.0)
    comprueba("dentro del borde", abs(px_in) < 1.0,
              f"x={x_borde_m * 0.95:.2f} m -> pan_x={px_in:+.2f}")
    comprueba("fuera del borde", abs(px_out) > 1.0,
              f"x={x_borde_m * 1.4:.2f} m -> pan_x={px_out:+.2f}")

    # 3. tope lateral ---------------------------------------------------
    print("\n3) TOPE LATERAL: +-12 px")
    cam = Camera(256, 224)
    px_lim, _ = estabiliza(cam, 40.0, 0.0)
    cam = Camera(256, 224)
    px_lim2, _ = estabiliza(cam, -40.0, 0.0)
    comprueba("x=+40 m (pelota a la derecha -> panea a la izquierda)",
              -12.001 <= px_lim <= -11.0, f"pan_x={px_lim:+.2f}")
    comprueba("x=-40 m (pelota a la izquierda -> panea a la derecha)",
              11.0 <= px_lim2 <= 12.001, f"pan_x={px_lim2:+.2f}")

    # 4. ley vertical ---------------------------------------------------
    print("\n4) LEY VERTICAL: 0 en 9.775, -17,9 en 11.885, -31 topado")
    casos = (
        (9.775, 0.0, 0.6),
        (11.885, -17.9, 1.5),
        (13.42, -31.0, 1.5),
        (11.30, -13.0, 1.5),
    )
    for z, esperado, tol in casos:
        cam = Camera(256, 224)
        _px, py = estabiliza(cam, 0.0, z)
        comprueba(f"z={z:.3f} m", abs(py - esperado) <= tol,
                  f"pan_y={py:+.2f}  (medido {esperado:+.1f}, "
                  f"diferencia {py - esperado:+.2f})")

    # 5. topes ----------------------------------------------------------
    print("\n5) TOPES: nunca fuera de -31..+2 y -12..+12")
    peor_x = 0.0
    peor_y = 0.0
    for z in (-13.0, -11.885, -6.0, 0.0, 6.0, 11.885, 14.0, 20.0):
        for x in (-40.0, -12.0, -6.0, 0.0, 6.0, 12.0, 40.0):
            cam = Camera(256, 224)
            for _ in range(60):
                cam.sigue_pelota(x, z)
            peor_x = max(peor_x, abs(cam.pan_x))
            peor_y = max(peor_y, abs(cam.pan_y))
            if not (cam.PAN_X_MIN <= cam.pan_x <= cam.PAN_X_MAX
                    and cam.PAN_Y_MIN <= cam.pan_y <= cam.PAN_Y_MAX):
                comprueba("recorte", False,
                          f"x={x} z={z} -> ({cam.pan_x:+.2f}, {cam.pan_y:+.2f})")
                return 1
    comprueba("todos los casos dentro de los topes", True,
              f"max |pan_x|={peor_x:.2f}  max |pan_y|={peor_y:.2f}")

    print(f"\n{'TODO BIEN' if fallos == 0 else str(fallos) + ' FALLOS'}")
    return 0 if fallos == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
