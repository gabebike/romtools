"""rebotes_origen.py - DONDE ATERREZA LA PELOTA, original contra replica.

Es la pregunta de la que cuelga TODO lo demas de la trayectoria.  El clon no
hace mas que repetir lo que calibro `calibra_vz.py`, y ese script busca para
cada familia el vz que hace caer la pelota en un PUNTO OBJETIVO:

    SENSYU -9.5   KYOUTUU -9.0   VOLLEY -6.5   L-VOLLEY -4.5
    H-VOLLEY -10.2   SMASH -7.5   SERVICE -4.2

O sea, golpes de fondo que caen a 9-10 m de la red, cuando la linea esta en
11.885.  Si eso es cierto, la pelota del original tambien cae ahi; y si el
original cae MAS CORTO, el arco alto del clon sobra entero y es de ahi de donde
sale la diferencia de altura.

COMO SE MIDE SIN SUPONER NADA
==============================
En el instante del rebote la pelota esta en el SUELO, asi que su sombra ocupa
exactamente la fila del suelo en esa profundidad.  De ahi sale la z:

    z = z_de_y_original(y_suelo)        y_suelo = y_sombra - pan_y

Y la x de la misma manera, con el centro medido (126.5) y la escala lateral:

    x = (x_pelota - pan_x - 126.5) / separacion(y_suelo) * 10.97

Nada de esto depende de la camara del clon: sale de las medidas del original
las cinco lineas y de los paneos ya extraidos por `fisica_original.py`.

El detector no ve el rebote exacto: la sombra solo se distingue con un hueco
de >= 1 fila (h >= 3,5 px), de modo que lo que se localiza es el MINIMO de la
altura dentro de cada vuelo, que esta a una distancia de un frame del rebote
verdadero (0.42 m a 25 m/s).  Se anota esa tolerancia en la salida.
"""

from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                "smash-tennis-py"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from src.render.camera import (               # noqa: E402
    z_de_y_original, separacion_original, y_suelo_original,
)

SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida")
CX_REF = 126.5          # centro de la pista en la pantalla de referencia
ANCHO_M = 10.97         # dobles
H_MIN = 3.5
H_REBOTE = 6.5          # px: a partir de aqui el minimo ya es un rebote


def rebotes(a: np.ndarray, sesgo: float) -> tuple[np.ndarray, np.ndarray]:
    """(z, x) de cada rebote detectado, en metros."""
    pel, som = a[:, 2], a[:, 3]
    pan_x, pan_y = a[:, 4], a[:, 5]
    m = (np.isfinite(pel) & np.isfinite(som)
         & (pel >= 0) & (pel <= 223) & (som >= 0) & (som <= 223)
         & (som - pel - sesgo >= H_MIN))
    h = som - pel - sesgo
    frame = a[:, 0]
    idx = np.nonzero(m)[0]
    zs, xs = [], []
    if len(idx) == 0:
        return np.array([]), np.array([])
    # trozos de frames consecutivos
    cortes = [0]
    for k in range(1, len(idx)):
        if frame[idx[k]] != frame[idx[k - 1]] + 1:
            cortes.append(k)
    cortes.append(len(idx))
    for a0, a1 in zip(cortes[:-1], cortes[1:]):
        seg = idx[a0:a1]
        if len(seg) < 4:
            continue
        hh = h[seg]
        k = int(np.argmin(hh))
        if hh[k] > H_REBOTE:
            continue
        # o es un minimo interior, o el tramo se acaba ahi (la sombra deja de
        # verse al tocar el suelo): las dos cosas son el rebote
        if not (k == 0 or k == len(hh) - 1 or (hh[k - 1] > hh[k]
                                               and hh[k + 1] >= hh[k])):
            continue
        i = int(seg[k])
        y_suelo = som[i] - pan_y[i]
        if not (20.0 < y_suelo < 215.0):
            continue
        z = z_de_y_original(float(y_suelo))
        sep = separacion_original(float(y_suelo))
        x = (pel[i] - pan_x[i] - CX_REF) / sep * ANCHO_M
        zs.append(z)
        xs.append(x)
    return np.array(zs), np.array(xs)


def resumen(nom: str, z: np.ndarray, x: np.ndarray) -> None:
    if len(z) == 0:
        print(f"{nom}: sin rebotes detectados")
        return
    print(f"{nom}: {len(z)} rebotes")
    print(f"   z (m)  min {z.min():6.2f}  p10 {np.percentile(z, 10):6.2f}  "
          f"mediana {np.median(z):6.2f}  p90 {np.percentile(z, 90):6.2f}  "
          f"max {z.max():6.2f}")
    print(f"   x (m)  min {x.min():6.2f}  mediana {np.median(x):6.2f}  "
          f"max {x.max():6.2f}   (semisimples = +-{4.115:.3f}, "
          f"dobles = +-{5.485:.3f})")
    # que lado: z<0 es el lado lejano (el del original no se sabe, pero la
    # pista es simetrica) y z>0 el cercano
    print(f"   reparto  lejos (z<0) {int((z < 0).sum()):3d}   "
          f"cerca (z>0) {int((z > 0).sum()):3d}")
    bins = np.arange(-14, 15, 2)
    cuenta = np.histogram(z, bins=bins)[0]
    print("   z por bins de 2 m (-14..14):")
    print("     " + " ".join(f"{int(c):2d}" for c in cuenta))
    print("     " + " ".join(f"{int(b):2d}" for b in bins[:-1]))
    dentro = np.abs(z) < 11.885
    print(f"   dentro de la linea de fondo (|z| < 11.885): "
          f"{int(dentro.sum())}/{len(z)} = {100.0 * dentro.mean():.0f} %")
    dentro2 = np.abs(z) < 6.40
    print(f"   dentro del cuadro de servicio (|z| < 6.40):   "
          f"{int(dentro2.sum())}/{len(z)} = {100.0 * dentro2.mean():.0f} %")


def rebotes_replica_exactos() -> tuple[np.ndarray, np.ndarray]:
    """Los rebotes EXACTOS del simulador, sin detector de imagen.

    OJO: `match.update()` VACIA `ball.events` al procesarlas, asi que no se
    pueden leer despues.  Lo que se mira es el contador `bounces`, que solo
    sube en el frame del rebote, y en ese mismo frame se lee la posicion.
    """
    from src.sim.match import Partido
    p = Partido(0, False, "night", 2, None, 1234)
    zs, xs = [], []
    prev = p.ball.ball.bounces
    for _f in range(2400):
        p.update(1 / 60.0)
        b = p.ball.ball
        # solo cuenta si es exactamente el siguiente: al relanzar la pelota
        # `bounces` vuelve a 0 y eso no es un rebote nuevo
        if b.bounces == prev + 1:
            zs.append(b.z)
            xs.append(b.x)
        prev = b.bounces
    return np.array(zs), np.array(xs)


def main() -> None:
    o = np.loadtxt(os.path.join(SALIDA, "fisica_original.csv"),
                   delimiter=",", skiprows=1)
    r = np.loadtxt(os.path.join(SALIDA, "fisica_nuestra.csv"),
                   delimiter=",", skiprows=1)

    print("ORIGINAL — rebotes detectados por minimo de altura (tolerancia")
    print("           ~1 frame = 0.42 m a 25 m/s)")
    resumen("  ", *rebotes(o, -0.5))
    print()
    print("REPLICA — por el MISMO detector, sobre la misma serie")
    resumen("  ", *rebotes(r, 0.0))
    print()
    print("REPLICA — los rebotes EXACTOS que devuelve el simulador")
    resumen("  ", *rebotes_replica_exactos())
    print()
    print("objetivo de calibra_vz.py por familia:")
    print("   SENSYU -9.5  KYOUTUU -9.0  VOLLEY -6.5  L-VOLLEY -4.5")
    print("   H-VOLLEY -10.2  SMASH -7.5  SERVICE -4.2")
    print("   (la linea de fondo esta en +-11.885 y la de servicio en +-6.40)")


if __name__ == "__main__":
    main()
