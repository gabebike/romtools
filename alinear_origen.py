"""alinear_origen.py - ¿En que frame reproduce la réplica la secuencia original?

La carpeta m7probe contiene 2400 capturas consecutivas de la MISMA pista noche
de orig400.png (comprobado: orig400.png == t00398..t00405, diferencia 0).  Eso
convierte un frame suelto en una secuencia entera, y permite medir dos cosas que
antes no se podian:

  1. ¿Que hace la pelota original durante 2400 frames?  (posicion en pantalla)
  2. ¿Existe un desfase D tal que nuestra simulacion en el frame N coincide con
     la original en el frame N+D?  Si existe, la replica SI reproduce el
     partido y el cotejo del 98% se puede alinear; si no existe, el error de los
     ~1133 px de jugadores no es de render, es que la réplica juega otra cosa.

Salida: salida/trayectoria_original.txt (x,y de la pelota por frame) y el
mejor desfase con su error medio.
"""

from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                "smash-tennis-py"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from src.sim.match import Partido            # noqa: E402
from src.render.camera import Camera         # noqa: E402

M7 = r"K:\Documents\Mesen2\LuaScriptData\m7probe"
SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida")
AMARILLO = np.array([189, 173, 0])
DT = 1 / 60.0


def pelota_original() -> np.ndarray:
    """(n_frames, 4) centro de la pelota en pantalla; NaN donde no hay pelota.

    SOLO la secuencia t*.png (2400 frames): m7probe contiene ademas q*,
    sc*, nav*, cam*, p* y mt*, que son otras capturas y no hay que mezclar.
    Comprobado: orig400.png == t00398..t00405 (diferencia 0 px).
    """
    files = sorted(f for f in os.listdir(M7)
                   if f.endswith(".png") and f.startswith("t")
                   and f[1:-4].isdigit())
    out = np.full((len(files), 4), np.nan)
    for i, fn in enumerate(files):
        a = np.array(Image.open(os.path.join(M7, fn)).convert("RGB")).astype(int)
        m = np.all(np.abs(a - AMARILLO) <= 8, axis=2)
        if m.sum() != 12:
            continue          # 12 px = la pelota; otros tamanos son HUD
        ys, xs = np.nonzero(m)
        out[i] = (xs.min() + 1.5, ys.min() + 1.5, xs.max() + 1.5, ys.max() + 1.5)
    return out


def pelota_nuestra(n: int) -> np.ndarray:
    """Se cachea en salida/trayectoria_nuestra.txt para no repetir la simulacion."""
    os.makedirs(SALIDA, exist_ok=True)
    cache_path = os.path.join(SALIDA, "trayectoria_nuestra.txt")
    if os.path.exists(cache_path):
        d = np.loadtxt(cache_path, skiprows=1)
        if len(d) >= n:
            return d[:n]
    p = Partido(0, False, "night", 2, None, 1234)
    cam = Camera(256, 224)
    out = np.full((n, 2), np.nan)
    for f in range(n):
        p.update(DT)
        b = p.ball.ball
        sx, sy, _ = cam.proyectar_y(b.x, b.z, b.y)
        out[f] = (sx + 1.5, sy + 1.5)
    with open(cache_path, "w", encoding="utf-8") as fh:
        fh.write("# frame cx cy\n")
        for f in range(n):
            fh.write(f"{f} {out[f,0]:.3f} {out[f,1]:.3f}\n")
    return out


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2400
    print("1) trayectoria ORIGINAL (m7probe)")
    orig = pelota_original()
    valida = np.nonzero(~np.isnan(orig[:, 0]))[0]
    print(f"   {len(valida)} frames con pelota de {len(orig)}")

    print("2) trayectoria NUESTRA (Partido, 0 humanos, noche, semilla 1234)")
    nues = pelota_nuestra(n)

    # centro de la pelota original
    o_x = (orig[:, 0] + orig[:, 2]) / 2.0
    o_y = (orig[:, 1] + orig[:, 3]) / 2.0

    print("3) busqueda del desfase D (la original va en N+D)")
    # rango limitado a +/-900 frames (15 s): fuera de ahi el partido ya ha
    # cambiado de punto y no hay nada que alinear.
    D_MIN, D_MAX = -900, 900
    mejor = None
    for d in range(D_MIN, D_MAX):
        a0, a1 = max(0, -d), min(n, len(orig) - d)
        if a1 - a0 < 60:
            continue
        idx = np.arange(a0, a1)
        j = idx + d
        ok = ~np.isnan(o_x[j]) & ~np.isnan(nues[idx, 0])
        if ok.sum() < 60:
            continue
        e = np.hypot(nues[idx[ok], 0] - o_x[j[ok]],
                     nues[idx[ok], 1] - o_y[j[ok]])
        e = float(np.mean(e))
        if mejor is None or e < mejor[0]:
            mejor = (e, d, int(ok.sum()))
    e, d, k = mejor
    print(f"   MEJOR desfase D={d:+d}: error medio {e:.1f} px sobre {k} frames")

    # error para los mejores desfases
    res = []
    for d in range(D_MIN, D_MAX):
        a0, a1 = max(0, -d), min(n, len(orig) - d)
        if a1 - a0 < 60:
            continue
        idx = np.arange(a0, a1)
        j = idx + d
        ok = ~np.isnan(o_x[j]) & ~np.isnan(nues[idx, 0])
        if ok.sum() < 60:
            continue
        res.append((float(np.mean(np.hypot(nues[idx[ok], 0] - o_x[j[ok]],
                                           nues[idx[ok], 1] - o_y[j[ok]]))),
                    d, int(ok.sum())))
    res.sort()
    print("\n   top 5 desfases:")
    for e, d, k in res[:5]:
        print(f"     D={d:+5d}  error={e:6.1f} px  muestras={k}")

    # ¿El error de arriba es solo un desplazamiento fijo de dibujo (centro del
    # sprite) o de verdad no hay correspondencia?  Se resta la media y se
    # recuenta: si se queda cerca de 0, las dos trayectorias son la misma.
    print("\n4) error DESPUES de restar el desplazamiento fijo medio")
    for e, d, k in res[:5]:
        a0, a1 = max(0, -d), min(n, len(orig) - d)
        idx = np.arange(a0, a1)
        j = idx + d
        ok = ~np.isnan(o_x[j]) & ~np.isnan(nues[idx, 0])
        dx = nues[idx[ok], 0] - o_x[j[ok]]
        dy = nues[idx[ok], 1] - o_y[j[ok]]
        er = float(np.mean(np.hypot(dx - np.median(dx), dy - np.median(dy))))
        print(f"     D={d:+5d}  fijo=({np.median(dx):+.1f},{np.median(dy):+.1f})"
              f"  error_residual={er:6.1f} px  muestras={k}")

    # 5) velocidades medias: sirve para ver si el partido es el mismo aunque
    #    el desfase no se encuentre (mismas velocidades => mismo tipo de golpe).
    print("\n5) rapidez de la pelota (px/frame) en pantalla")
    for nom, t in (("original", np.hypot(np.diff(o_x), np.diff(o_y))),
                   ("nuestra  ", np.hypot(np.diff(nues[:, 0]), np.diff(nues[:, 1])))):
        v = t[np.isfinite(t)]
        v = v[v > 0.01]
        print(f"   {nom}: media={np.mean(v):.2f}  p90={np.percentile(v,90):.2f}"
              f"  max={np.max(v):.2f}  muestras={len(v)}")

    os.makedirs(SALIDA, exist_ok=True)
    with open(os.path.join(SALIDA, "trayectoria_original.txt"), "w",
              encoding="utf-8") as fh:
        fh.write("# frame  cx  cy   (NaN = sin pelota de 12 px)\n")
        for i in range(len(orig)):
            cx, cy = o_x[i], o_y[i]
            fh.write(f"{i+1:5d} {'nan' if np.isnan(cx) else f'{cx:.1f}'} "
                     f"{'nan' if np.isnan(cy) else f'{cy:.1f}'}\n")
    print(f"\n   -> salida/trayectoria_original.txt")


if __name__ == "__main__":
    main()
