"""comparar_fisica.py - La física de la pelota: original contra réplica, a la par.

`fisica_original.py` mide los dos objetos de la pelota en los 2400 frames de
m7probe (la secuencia de la que es copia exacta orig400.png).  Aquí se repite
el mismo cálculo para la réplica y se comparan con el MISMO filtro, porque la
detección de la sombra del original tiene un suelo artificial:

    la sombra solo se acepta con hueco >= 1 fila, o sea h >= 3.5 px

Si a la réplica no se le aplica el mismo filtro, sale una altura mediana
falsamente baja (la pelota reposando sobre el suelo cuenta como 0).  Con el
filtro igualado, la comparación es honesta.

Sale en pantalla y en salida/fisica_comparada.csv.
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
H_MIN = 3.5            # suelo de la deteccion del original (hueco >= 1 fila)


def nuestra(n: int) -> np.ndarray:
    """(n, 6): frame, pel_x, pel_y, sombra_y, pan_x, pan_y (pan = 0)."""
    cache = os.path.join(SALIDA, "fisica_nuestra.csv")
    if os.path.exists(cache):
        d = np.loadtxt(cache, delimiter=",", skiprows=1)
        if len(d) >= n:
            return d[:n]
    cam = Camera(256, 224)
    p = Partido(0, False, "night", 2, None, 1234)
    out = np.full((n, 6), np.nan)
    for f in range(n):
        p.update(DT)
        b = p.ball.ball
        sx_s, sy_s, _ = cam.proyectar(b.x, b.z)
        sx_b, sy_b, _ = cam.proyectar_y(b.x, b.z, b.y)
        out[f] = (f + 1, sx_b, sy_b, sy_s, 0.0, 0.0)
    os.makedirs(SALIDA, exist_ok=True)
    with open(cache, "w", encoding="utf-8") as fh:
        fh.write("frame,pel_x,pel_y,sombra_y,pan_x,pan_y\n")
        for r in out:
            fh.write(",".join("nan" if np.isnan(v) else f"{v:.3f}" for v in r)
                     + "\n")
    return out


def preparar(a: np.ndarray, sesgo_centro: float = 0.0) -> dict:
    """Filtra con el MISMO criterio la deteccion del original y la réplica.

    `sesgo_centro` corrige el medio pixel entre el centro del sprite medido en
    la captura (media de sus filas) y el centro que devuelve la proyección: un
    circulo de 4 px centrado en cy ocupa cy-2..cy+1, cuya media es cy-0.5.
    Solo afecta al original, que se mide de los pixeles; la réplica se mide de
    la proyeccion.
    """
    frame, pel_x, pel_y, som_y, pan_x, pan_y = (a[:, i] for i in range(6))
    # en pantalla, pelota y sombra visibles, y con el hueco del original
    ok = (np.isfinite(pel_y) & np.isfinite(som_y)
          & (pel_y >= 0) & (pel_y <= 223) & (som_y >= 0) & (som_y <= 223)
          & ((som_y - pel_y) >= H_MIN))
    d = {"frame": frame[ok], "pel_x": pel_x[ok], "pel_y": pel_y[ok],
         "som_y": som_y[ok], "pan_x": pan_x[ok], "pan_y": pan_y[ok],
         "n_todos": int(np.isfinite(pel_y).sum()), "n": int(ok.sum())}
    cam = Camera(256, 224)
    if d["n"] > 50:
        yy = d["som_y"] - np.nan_to_num(d["pan_y"])
        z = np.array([cam.z_de_y(float(v)) for v in yy])
        pxm = np.array([cam.px_m_vertical(float(v)) for v in z])
        d["h_px"] = d["som_y"] - d["pel_y"] + sesgo_centro
        d["h_m"] = d["h_px"] / pxm
        d["z"] = z
        e = np.array([cam.escala_x(float(v)) for v in z])
        d["x_m"] = (d["pel_x"] - 128.0 - np.nan_to_num(d["pan_x"])) / e
        df = np.diff(d["frame"])
        d["v_ms"] = np.abs(np.diff(d["x_m"])) / (df * DT)
    return d


def fila(nombre: str, v: np.ndarray) -> None:
    if len(v) == 0:
        print(f"    {nombre}: sin datos")
        return
    print(f"    {nombre:28} mediana {np.median(v):7.2f}  "
          f"p5 {np.percentile(v,5):7.2f}  p95 {np.percentile(v,95):7.2f}  "
          f"max {v.max():7.2f}")


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2400
    print("cargando la replica y el original con el mismo filtro ...")
    o = preparar(np.loadtxt(os.path.join(SALIDA, "fisica_original.csv"),
                            delimiter=",", skiprows=1), sesgo_centro=-0.5)
    r = preparar(nuestra(n))

    print(f"\nframes con pelota detectada  original {o['n_todos']:5d}   "
          f"replica {r['n_todos']:5d}")
    print(f"frames comparables (h >= {H_MIN} px, todo en pantalla)")
    print(f"                        original {o['n']:5d}   replica {r['n']:5d}")

    for nom, d in (("ORIGINAL", o), ("REPLICA ", r)):
        print(f"\n{nom}")
        if d["n"] < 50:
            print("    muy pocos datos")
            continue
        fila("altura en pantalla (px)", d["h_px"])
        fila("altura en metros", d["h_m"])
        fila("profundidad z (m)", d["z"])
        v = d["v_ms"]
        v = v[np.isfinite(v) & (v < 100)]        # descarta los teletransportes
        fila("rapidez lateral |vx| (m/s)", v)
        # ¿la pelota se para? (frames en los que no se mueve)
        print(f"    {'frames con la pelota parada':28} "
              f"{100.0 * float(np.mean(np.hypot(np.diff(d['pel_x']), np.diff(d['pel_y'])) < 0.01)):.1f} %")

    # ¿la pelota del original se sale de la pantalla alguna vez?
    a = np.loadtxt(os.path.join(SALIDA, "fisica_original.csv"),
                   delimiter=",", skiprows=1)
    print("\nfueras de pantalla (256x224)")
    for nom, d in (("original", a), ("replica ", np.loadtxt(
            os.path.join(SALIDA, "fisica_nuestra.csv"), delimiter=",",
            skiprows=1))):
        px, py = d[:, 1], d[:, 2]
        m = np.isfinite(px)
        print(f"    {nom}: {int((m & ((px < 0) | (px > 255))).sum())} con x fuera, "
              f"{int((m & ((py < 0) | (py > 223))).sum())} con y fuera "
              f"de {int(m.sum())}")


if __name__ == "__main__":
    main()
