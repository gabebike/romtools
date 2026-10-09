"""apices.py - La altura MAXIMA de cada vuelo, original contra replica.

La altura mediana no basta para juzgar si la pelota vuela igual: una pelota que
pasa media vez por las nubes y media vez rasante puede tener la mediana de otra
que vuela siempre a media altura.  Lo que define la sensacion del juego es el
APICE de cada vuelo, y ese se puede medir en los dos casos con el mismo criterio:

  vuelo  = racha de frames consecutivos con la pelota y su sombra en pantalla
  apice  = el maximo local de (y_sombra - y_pelota) dentro del vuelo, siempre que
           no este en el borde de la racha (si lo esta, el maximo real es fuera
           del tramo observado y no sirve)

Se aplica el MISMO filtro a los dos.  La sombra del original solo se detecta con
hueco >= 1 fila (h >= 3,5 px), asi que ese filtro es el techo de observacion en
ambos; ademas h debe ser >= 3,5 para que la muestra sea comparable.

Salida: tabla de apices y una comparacion directa.
"""

from __future__ import annotations

import os
import sys

import numpy as np

SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida")
H_MIN = 3.5
PX_M = 16.411          # calibrado con la red: 15 px / 0,914 m


def cargar(nombre: str) -> np.ndarray:
    return np.loadtxt(os.path.join(SALIDA, nombre), delimiter=",", skiprows=1)


def vuelos(a: np.ndarray, sesgo: float) -> list[np.ndarray]:
    """Rachas de frames consecutivos en pantalla y con h >= H_MIN."""
    pel, som = a[:, 2], a[:, 3]
    m = (np.isfinite(pel) & np.isfinite(som)
         & (pel >= 0) & (pel <= 223) & (som >= 0) & (som <= 223)
         & (som - pel - sesgo >= H_MIN))
    h = som - pel - sesgo
    # agrupar por NUMERO DE FRAME, no por posicion de fila
    frame = a[:, 0]
    idx = np.nonzero(m)[0]
    if len(idx) == 0:
        return []
    grupos: list[np.ndarray] = []
    st = idx[0]
    for k in range(1, len(idx)):
        if frame[idx[k]] != frame[idx[k - 1]] + 1:
            grupos.append(h[st:idx[k - 1] + 1])
            st = idx[k]
    grupos.append(h[st:idx[-1] + 1])
    return grupos


def main() -> None:
    for nombre, sesgo, nom in (("fisica_original.csv", -0.5, "ORIGINAL"),
                               ("fisica_nuestra.csv", 0.0, "REPLICA")):
        a = cargar(nombre)
        gr = vuelos(a, sesgo)
        alturas = np.concatenate(gr) if gr else np.array([])
        aps = []
        for seg in gr:
            if len(seg) < 5:
                continue
            k = int(np.argmax(seg))
            if 0 < k < len(seg) - 1:
                aps.append(float(seg[k]))
        aps = np.array(aps)
        print(f"{nom}: {len(gr)} vuelos con la pelota en el aire")
        print(f"   frames medibles            {len(alturas)}")
        if len(aps) >= 5:
            print(f"   apices (px)  mediana {np.median(aps):5.1f}   "
                  f"p90 {np.percentile(aps, 90):5.1f}   max {aps.max():5.1f}")
            print(f"   apices (m)   mediana {np.median(aps) / PX_M:5.2f}   "
                  f"p90 {np.percentile(aps, 90) / PX_M:5.2f}   "
                  f"max {aps.max() / PX_M:5.2f}")
            bins = np.arange(0, 78, 6)
            cuenta = np.histogram(aps, bins=bins)[0]
            print("   apices por bins de 6 px (0-6, 6-12, ...):")
            print("     " + "  ".join(f"{int(c):2d}" for c in cuenta))
            print(f"   duracion del vuelo (frames)  mediana "
                  f"{np.median([len(s) for s in gr]):5.1f}   max "
                  f"{max(len(s) for s in gr):4d}")
        print()
    print("nota: el filtro h >= 3,5 px es el suelo del detector de sombra del")
    print("      original; se aplica a los dos lados para que la comparacion sea")
    print("      justa.  PX_M = 16,411 px/m esta calibrado con la red (15 px /")
    print("      0,914 m), no con la pelota.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
