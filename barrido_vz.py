"""barrido_vz.py - Cuanto hay que bajar la elevacion para igualar al original.

EL PROBLEMA MEDIDO
==================
La tabla `VZ_POR_GOLPE` de shots.py no se calibro contra el ROM: se calibro
contra `diag_prototipo.py`, el prototipo HTML de 400x600 de este mismo proyecto
(ver la cabecera de shots.py).  El ROM dice otra cosa, y ahora se puede medir
sobre los 2400 frames de m7probe:

    ORIGINAL   la pelota NUNCA pasa de 39 px = 2,38 m   (775 frames medibles)
    REPLICA    pasa de 40 px en 446 frames de 2230      (max 66 px = 4,02 m)

    frames por encima de 2,44 m     original     0
                                     replica   446

La ventana de busqueda de la sombra es `y_bot + 100` filas (fisica_original.py
linea 127), o sea 6,1 m: el techo NO es un artefacto del detector.

QUE SE BARRA
============
El factor `k` que multiplica `VZ_POR_GOLPE`.  No es lo unico que sube la
bola: `match.py` anade despues la rampa de rally (`sp *= rally`, hasta 1.30, que
multiplica la vz igual que la horizontal) y un lazo que levanta la elevacion si
hace falta para pasar la red.  Por eso el efecto de `k` NO es lineal y hay que
MEDIRLO en vez de calcularlo.

QUE NO SE PUEDE ROMPER
=======================
  1. Los 24 golpes tienen que pasar la red y caer en pista con los tres
     extremos del rango de fuerza (72/72), que es la paridad de REFERENCIA.md.
  2. `python test.py` tiene que seguir dando TODO CORRECTO, en particular
     "hubo al menos un punto en 60 s".
  3. Los puntos por minuto no se pueden desplomar.

Salida: una tabla con k, las tres comprobaciones y las cifras de altura.
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                "smash-tennis-py"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from src.sim import court, shots                       # noqa: E402
from src.sim.ball import BallSim                       # noqa: E402
from src.sim.match import Partido                      # noqa: E402
from src.render.camera import Camera, z_de_y_original   # noqa: E402

SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida")
PX_M = 16.411
TECHO_ORIGINAL = 40.0        # px: el original llega a 39 y nunca a 40
APICE_ORIGINAL = 28.0        # px: mediana de los 19 apices del original
MEDIANA_ORIGINAL = 19.0      # px: mediana de altura del original
FACTORES = (0.938, 1.0, 1.059)
ORIGEN = {'SERVICE': (12.20, 2.85), 'SMASH': (3.00, 2.30)}
ORIGEN_NORMAL = (8.50, 1.05)
LIMITE_Z = {'SERVICE': 6.40}          # el cuadro de saque acaba en 6.40


def aplicar_k(k: float) -> None:
    """Reconstruye la tabla de golpes con los vz multiplicados por k."""
    base = tuple(v * k for v in _VZ_BASE)
    shots.VZ_POR_GOLPE = base
    shots.SHOTS = shots._build()


_VZ_BASE = shots.VZ_POR_GOLPE


def tabla(k: float) -> tuple[int, int, list[float]]:
    """(pasan, total, apices de los 24 golpes) con los tres extremos de fuerza."""
    ok = 0
    total = 0
    apices = []
    for idx in range(24):
        sh = shots.shot(idx)
        z0, y0 = ORIGEN.get(sh.family, ORIGEN_NORMAL)
        z0 = abs(z0)
        for factor in FACTORES:
            total += 1
            sim = BallSim(court.SURFACES['hard'])
            la = math.atan2(sh.vz, max(4.0, sh.speed * factor))
            v = sh.speed * factor
            sim.launch(0.6, y0, z0, 0.0, v * math.sin(la), -v * math.cos(la),
                       sh.spin)
            b = sim.ball
            cruce = None
            apice = y0
            for _ in range(400):
                z_ant, y_ant = b.z, b.y
                sim.step(1 / 60)
                apice = max(apice, b.y)
                if cruce is None and (z_ant > 0) != (b.z > 0):
                    cruce = y_ant
                if b.bounces >= 1:
                    if cruce is None:
                        cruce = y_ant
                    lim = LIMITE_Z.get(sh.family, court.BASELINE_HALF)
                    dentro = (-lim - 1e-6) <= b.z <= 1e-6
                    if cruce is not None and cruce >= court.NET_HEIGHT and dentro:
                        ok += 1
                    break
                if not b.alive:
                    break
            if cruce is not None and cruce >= court.NET_HEIGHT:
                apices.append(apice)
    return ok, total, apices


def alturas_original() -> np.ndarray:
    """Alturas del original con EL MISMO filtro que se aplica a la replica.

    Tres condiciones, identicas en los dos lados:
      - la pelota y su sombra en pantalla
      - h >= 3,5 px, que es el suelo del detector de sombra del original
      - la sombra CAE EN LA PISTA (|z| < 11.885).  Este tercero es el que
        hace justa la comparacion: el lanzamiento del saque y el contacto en el
        cenit ocurren DETRAS de la linea de fondo, y ahi en el original la
        sombra la tapa el propio servidor (el detector busca px negros entre
        +-5 px de la x de la pelota, y el sprite del jugador no los tiene).
        Sin este filtro el clon contaria esos frames y el original no, y la
        diferencia saldria inflada.
    """
    a = np.loadtxt(os.path.join(SALIDA, "fisica_original.csv"),
                   delimiter=",", skiprows=1)
    pel, som, pan_y = a[:, 2], a[:, 3], a[:, 5]
    m = (np.isfinite(pel) & np.isfinite(som)
         & (pel >= 0) & (pel <= 223) & (som >= 0) & (som <= 223))
    h = som - pel - 0.5
    z = np.array([z_de_y_original(float(v - p)) if np.isfinite(v)
                  and np.isfinite(p) else np.nan
                  for v, p in zip(som, pan_y)])
    m &= (h >= 3.5) & (np.abs(z) < court.BASELINE_HALF)
    return h[m]


def partido(k: float) -> dict[str, float]:
    """2400 frames de partido: alturas, puntos y ritmo."""
    cam = Camera(256, 224)
    p = Partido(0, False, "night", 2, None, 1234)
    hs = []
    puntos = 0
    fuera = 0
    for _f in range(2400):
        p.update(1 / 60.0)
        if len(p.log) > puntos:
            puntos = len(p.log)
        b = p.ball.ball
        _sx, sy_b, _e = cam.proyectar_y(b.x, b.z, b.y)
        _sx, sy_s, _e = cam.proyectar(b.x, b.z)
        if not (0 <= sy_b <= 223 and 0 <= sy_s <= 223):
            fuera += 1
            continue
        h = sy_s - sy_b
        # mismo filtro que alturas_original: la sombra dentro de la pista
        if abs(cam.z_de_y(sy_s)) >= court.BASELINE_HALF:
            continue
        if h >= 3.5:
            hs.append(h)
    h = np.array(hs)
    res: dict[str, float] = {'n': float(len(h))}
    res['mediana'] = float(np.median(h)) if len(h) else float('nan')
    res['max'] = float(h.max()) if len(h) else float('nan')
    res['sobre40'] = float((h >= TECHO_ORIGINAL).sum())
    res['puntos'] = float(puntos)
    res['fuera'] = float(fuera)
    return res


def main() -> None:
    ho = alturas_original()
    print("ORIGINAL (mismo filtro: en pantalla, h>=3.5, sombra dentro de pista)")
    print(f"   frames {len(ho):4d}   mediana {np.median(ho):5.1f} px = "
          f"{np.median(ho) / PX_M:.2f} m   max {ho.max():5.1f} px = "
          f"{ho.max() / PX_M:.2f} m   h>=40 px: "
          f"{int((ho >= TECHO_ORIGINAL).sum())}")
    print("   fuera de pantalla: 0 de 1702 frames con la pelota detectada")
    print()
    ks = [float(v) for v in (sys.argv[1:] or ["1.0"])]
    print(f"k es un multiplicador SOBRE la tabla actual; la escala del ROM "
          f"guardada es {shots.ESCALA_VZ_ROM}")
    print(f"{'k':>6} {'escala':>7} {'tabla':>9} {'frames':>7} {'mediana':>8} "
          f"{'max':>7} {'>=40px':>7} {'fuera':>7} {'puntos':>7} {'apice':>7}")
    print("-" * 82)
    for k in ks:
        aplicar_k(k)
        ok, total, ap = tabla(k)
        r = partido(k)
        apm = float(np.median(ap)) if ap else float('nan')
        print(f"{k:6.2f} {k * shots.ESCALA_VZ_ROM:7.3f} "
              f"{ok:4d}/{total:<4d} {r['n']:7.0f} {r['mediana']:7.1f} "
              f"{r['max']:6.1f} {r['sobre40']:7.0f} {r['fuera']:7.0f} "
              f"{r['puntos']:7.0f} {apm:7.2f}")
    print()
    print("objetivo:  tabla = total/total,  mediana ~ la del original,")
    print("           max ~ la del original,  >=40px = 0,  fuera = 0,")
    print("           puntos sin desplomar")


if __name__ == "__main__":
    main()
