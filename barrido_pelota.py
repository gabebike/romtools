"""barrido_pelota.py - ¿Alcanza nuestra simulacion la pelota del original?

orig400.png (pista noche, frame 400 del emulador) tiene:
    pelota   x86..89  y75..78     (12 px, Color8(189,173,0))
    sombra   x86..90  y114..116    (7 px)  -> proyeccion del SUELO de la pelota

Es decir, la sombra da la posicion en el plano de la pista: (88, 115).
Este script arranca el Partido igual que Main.gd (0 humanos, simples, noche,
2 sets, sin personajes fijos, semilla 1234) y recorre N frames proyectando a la
pantalla de referencia (256x224) para ver si en algun frame cae ahi.

Si NUNCA cae, la replica no reproduce la captura: entonces el cotejo del 98% es
la pista estatica y no hay frame en el que encajen la pelota y los jugadores.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                "smash-tennis-py"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from src.sim.match import Partido            # noqa: E402
from src.render.camera import Camera         # noqa: E402

SOMBRA = (88, 115)      # suelo de la pelota en orig400.png
PELOTA = (87, 76)       # la pelota en el aire
DT = 1 / 60.0


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
    p = Partido(0, False, "night", 2, None, 1234)
    cam = Camera(256, 224)
    mejor = (1 << 30, -1, None, None)
    hits = []
    for f in range(n):
        p.update(DT)
        b = p.ball.ball
        sx, sy, _ = cam.proyectar(b.x, b.z)              # suelo (sombra)
        aire, _by, _ = cam.proyectar_y(b.x, b.z, b.y)
        d = abs(sx - SOMBRA[0]) + abs(sy - SOMBRA[1])
        if d < mejor[0]:
            mejor = (d, f, (sx, sy), (aire, _by))
        if abs(sx - SOMBRA[0]) <= 3 and abs(sy - SOMBRA[1]) <= 3:
            hits.append((f, sx, sy, aire, _by))
        if f % 250 == 0:
            print(f"  f{f:5d} sombra=({sx:3d},{sy:3d}) pelota_aire=({aire:3d},{_by:3d})")

    print(f"\nmejor acercamiento al suelo {SOMBRA}: frame {mejor[1]} "
          f"sombra={mejor[2]} pelota={mejor[3]}  (Manhattan={mejor[0]})")
    if hits:
        print(f"frames con la sombra a <=3 px: {len(hits)}  ej. {hits[:6]}")
    else:
        print("frames con la sombra a <=3 px: NINGUNO")
    print("\njugadores en el mejor frame (o en f0):")
    fi = mejor[1] if hits == [] and mejor[1] >= 0 else (hits[0][0] if hits else 0)
    p2 = Partido(0, False, "night", 2, None, 1234)
    cam2 = Camera(256, 224)
    for f in range(fi + 1):
        p2.update(DT)
    for i, j in enumerate(p2.jugadores):
        sx, sy, _ = cam2.proyectar(j.x, j.z)
        print(f"   jugador {i}  x={j.x:+.2f} z={j.z:+.2f} lado={j.lado:+.0f}"
              f"  ->  suelo ({sx},{sy})")
    print("   orig400: cerca (149..169,168..197)  lejos (0..27,20..45)")


if __name__ == "__main__":
    main()
