"""fisica_original.py - Mide la FISICA DE LA PELOTA DEL ORIGINAL, de verdad.

Hasta ahora la fisica solo se habia cotejado Godot contra Python (24/24), que
es un cotejo entre dos copias: no dice nada de si el original bota igual.

La secuencia m7probe/t*.png (2400 frames) es de la MISMA pista noche que
orig400.png (comprobado: orig400 == t00398..t00405, diferencia 0 px), y en cada
frame hay DOS objetos medibles de la pelota:

    pelota   x86..89  y75..78    amarillo (189,173,0), 12 px exactos
    sombra   x86..90  y114..116  negro puro (0,0,0), 7 px

La sombra es la proyeccion del SUELO de la pelota, y ambas comparten la misma
x de mundo.  Por eso:

    altura_en_pantalla = y_sombra - y_pelota        <- INDEPENDIENTE DEL PANEO
    z (fondo)          = f(y_sombra)                <- necesita el paneo vertical
    x (lateral)        = f(x_pelota)                <- pan_x medido: +-1 px

Se compara con lo que proyecta la replica, para responder a una pregunta que
antes no se podia contestar: ¿la pelota del clon sube y baja como la del
original?

Salida por pantalla y salida/fisica_original.csv.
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
Y_FAR_REF = 47          # fila de la linea de fondo lejana con pan_x = pan_y = 0


def bordes_laterales(img: np.ndarray) -> float | None:
    """x del centro de la pista en las filas bajas, con subpixel (panefino)."""
    izq, der = [], []
    for y in (150, 156, 162, 168, 174, 180):
        p = img[y].astype(np.float64).min(axis=1)
        bg, hi = float(np.median(p)), float(p.max())
        if hi - bg < 40:
            continue
        u = bg + (hi - bg) * 0.5
        cruces = []
        for i in range(len(p) - 1):
            a, b = p[i], p[i + 1]
            if (a < u) != (b < u):
                cruces.append(i + ((u - a) / (b - a) if b != a else 0.0))
        if len(cruces) >= 2:
            izq.append(cruces[0])
            der.append(cruces[-1])
    if len(izq) < 3:
        return None
    sep = float(np.mean(der) - np.mean(izq))
    if not (206 <= sep <= 228):       # frame sucio: sprite en el lateral
        return None
    return (float(np.mean(izq)) + float(np.mean(der))) / 2.0


def fila_fondo(img: np.ndarray) -> float | None:
    """Paneo vertical a partir de dos lineas horizontales estaticas.

    En t00400 (que es orig400, paneo 0) las filas con mas de 60 px claros son
    47 (linea de fondo lejana), 78, 103..106 (red) y 205, 206 (fondo cercano).
    Se usan las dos lineas de fondo porque son las que mas se separan y por lo
    tanto dan el paneo con menos ruido; si solo aparece una, se usa esa.
    """
    claros = (img.astype(int).min(axis=2) > 120).sum(axis=1)
    estimaciones = []
    buenos = [y for y in range(25, 76) if claros[y] > 60]
    if buenos:
        y = buenos[0]
        while y + 1 < 76 and claros[y + 1] > 60:
            y += 1
        estimaciones.append(y - 47.0)
    buenos = [y for y in range(185, 219) if claros[y] > 60]
    if buenos:
        y = buenos[-1]
        while y - 1 >= 185 and claros[y - 1] > 60:
            y -= 1
        estimaciones.append(y - 205.5)
    if not estimaciones:
        return None
    if len(estimaciones) == 2 and abs(estimaciones[0] - estimaciones[1]) > 6:
        return None          # las dos lineas no concuerdan: frame sucio
    return float(np.mean(estimaciones))


def objetos(img: np.ndarray) -> tuple[tuple[float, float] | None,
                                      tuple[float, float] | None]:
    """(centro de la pelota, centro de su sombra) o (None, None).

    La sombra es una ELIPSE de 5x3 con dibujo 3/5/3 = 11 px (medido en t00060:
    y37..39).  Cuando cae sobre la malla de la red se le comen 4 px y quedan 7
    (t00400: y114..116), y si un jugador la tapa no hay sombra.  Por eso el
    filtro es: 2..4 filas, ancho <= 5, entre 5 y 11 px negros, centrados en la
    x de la pelota, y nunca pegados a ella (hueco >= 1).
    """
    m = np.all(np.abs(img.astype(int) - AMARILLO) <= 8, axis=2)
    if int(m.sum()) != 12:            # 12 px = la pelota; el HUD amarillo no
        return None, None
    ys, xs = np.nonzero(m)
    pcx = float(xs.mean())
    pcy = float(ys.mean())
    y_bot = int(ys.max())

    neg = np.all(img.astype(int) == 0, axis=2)
    x0, x1 = max(0, int(pcx) - 5), min(256, int(pcx) + 6)
    if x1 <= x0:
        return (pcx, pcy), None
    band = neg[:, x0:x1]
    filas = np.nonzero(band.any(axis=1))[0]
    filas = filas[(filas > y_bot) & (filas < y_bot + 100)]
    if len(filas) == 0:
        return (pcx, pcy), None

    grupos = [[int(filas[0])]]
    act = [int(filas[0])]
    for r in filas[1:]:
        if int(r) - act[-1] <= 2:
            act.append(int(r))
        else:
            grupos.append(act)
            act = [int(r)]
    grupos.append(act)

    mejor = None
    for g in grupos:
        if not (2 <= len(g) <= 4):
            continue
        sub = band[g]
        n_px = int(sub.sum())
        if not (5 <= n_px <= 11):
            continue
        _yy, xx = np.nonzero(sub)
        ancho = int(xx.max() - xx.min() + 1)
        if ancho > 5:
            continue
        gx = x0 + float(xx.mean())
        if abs(gx - pcx) > 2.0:
            continue
        hueco = g[0] - y_bot
        if hueco < 1:
            continue
        # se prefiere la elipse completa (11 px, 3 filas)
        puntuacion = (2 if n_px >= 7 else 0) + (2 if len(g) == 3 else 0) \
            + (1 if ancho == 5 else 0)
        if mejor is None or puntuacion > mejor[0]:
            mejor = (puntuacion, g, n_px, ancho, gx)
    if mejor is None:
        return (pcx, pcy), None
    g = mejor[1]
    # el centro de la elipse se calcula con todos los px negros de esas filas
    sub = band[g]
    _yy, xx = np.nonzero(sub)
    gx = x0 + float(xx.mean())
    gy = float(np.mean(g))
    return (pcx, pcy), (gx, gy)


def medir_original() -> np.ndarray:
    """(n, 6): frame, pelota_x, pelota_y, sombra_y, pan_x, pan_y (NaN si falta)."""
    cache = os.path.join(SALIDA, "fisica_original.csv")
    if os.path.exists(cache):
        return np.loadtxt(cache, delimiter=",", skiprows=1)

    files = sorted(f for f in os.listdir(M7)
                   if f.endswith(".png") and f.startswith("t") and f[1:-4].isdigit())
    filas = []
    cens, pans = [], []
    for i, fn in enumerate(files):
        img = np.asarray(Image.open(os.path.join(M7, fn)).convert("RGB"))
        pel, som = objetos(img)
        cens.append(bordes_laterales(img))
        pans.append(fila_fondo(img))
        if pel is None:
            filas.append([i + 1, np.nan, np.nan, np.nan])
        else:
            filas.append([i + 1, pel[0], pel[1],
                          np.nan if som is None else som[1]])
        if i % 400 == 0:
            print(f"   ...{i}/{len(files)}")

    # El paneo se mide RELATIVO A t00400, que es el frame identico a
    # orig400.png y por lo tanto el que dibuja nuestra replica con --sinpaneo.
    cens = np.array(cens, dtype=float)
    ref = cens[399] if 399 < len(cens) and np.isfinite(cens[399]) \
        else float(np.nanmedian(cens))
    pans = np.array([np.nan if v is None else v for v in pans], dtype=float)
    for i in range(len(filas)):
        filas[i].append(np.nan if not np.isfinite(cens[i]) else cens[i] - ref)
        filas[i].append(pans[i])
    arr = np.array(filas, dtype=float)
    os.makedirs(SALIDA, exist_ok=True)
    with open(cache, "w", encoding="utf-8") as fh:
        fh.write("frame,pel_x,pel_y,sombra_y,pan_x,pan_y\n")
        for r in arr:
            fh.write(",".join("nan" if np.isnan(v) else f"{v:.3f}" for v in r) + "\n")
    return arr


def resumen(nombre: str, frame, pel_x, pel_y, som_y, pan_x, pan_y, cam) -> None:
    ok = np.isfinite(pel_y) & np.isfinite(som_y)
    n = int(ok.sum())
    if n == 0:
        print(f"  {nombre}: sin medidas")
        return
    h = som_y[ok] - pel_y[ok]                    # altura en PIXELOS de pantalla
    print(f"  {nombre}: {n} frames con pelota+sombra")
    print(f"    altura en pantalla (px) : mediana {np.median(h):5.1f} "
          f"p5 {np.percentile(h,5):5.1f} p95 {np.percentile(h,95):5.1f} "
          f"max {h.max():5.1f}")
    # a metros: hace falta z, y para z hace falta el paneo vertical
    ok2 = ok & np.isfinite(pan_y) & np.isfinite(pan_x)
    if ok2.sum() > 50:
        z = np.array([cam.z_de_y(float(v)) for v in (som_y[ok2] - pan_y[ok2])])
        pxm = np.array([cam.px_m_vertical(float(v)) for v in z])
        hm = (som_y[ok2] - pel_y[ok2]) / pxm
        print(f"    con paneo medido: {int(ok2.sum())} frames")
        print(f"    altura en METROS         : mediana {np.median(hm):5.2f} "
              f"p5 {np.percentile(hm,5):5.2f} p95 {np.percentile(hm,95):5.2f} "
              f"max {hm.max():5.2f}")
        print(f"    profundidad z (m)        : mediana {np.median(z):5.2f} "
              f"p5 {np.percentile(z,5):5.2f} p95 {np.percentile(z,95):5.2f}")
        # rapidez lateral en m/s a partir de la x de mundo
        e = np.array([cam.escala_x(float(v)) for v in z])
        xw = (pel_x[ok2] - 128.0 - np.nan_to_num(pan_x[ok2])) / e
        df = np.diff(frame[ok2])
        v = np.abs(np.diff(xw)) / (df * DT)
        v = v[np.isfinite(v) & (df > 0)]
        if len(v):
            print(f"    rapidez lateral |vx| (m/s): media {v.mean():5.2f} "
                  f"p90 {np.percentile(v,90):5.2f} max {v.max():5.2f}")
    print()


def main() -> None:
    os.makedirs(SALIDA, exist_ok=True)
    print("1) ORIGINAL (m7probe/t*.png, 2400 frames)")
    a = medir_original()
    px = a[:, 4]
    print(f"   paneo lateral  : {np.nanmin(px):+.1f} .. {np.nanmax(px):+.1f} "
          f"(medido en {int(np.isfinite(px).sum())} frames)")
    py = a[:, 5]
    print(f"   paneo vertical : {np.nanmin(py):+.1f} .. {np.nanmax(py):+.1f} "
          f"(medido en {int(np.isfinite(py).sum())} frames)")
    print()
    cam = Camera(256, 224)
    resumen("ORIGINAL", a[:, 0], a[:, 1], a[:, 2], a[:, 3], px, py, cam)

    print("2) NUESTRA REPLICA (Partido, 0 humanos, noche, semilla 1234)")
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2400
    p = Partido(0, False, "night", 2, None, 1234)
    ours = np.full((n, 3), np.nan)
    for f in range(n):
        p.update(DT)
        b = p.ball.ball
        sx_s, sy_s, _ = cam.proyectar(b.x, b.z)          # suelo = sombra
        sx_b, sy_b, _ = cam.proyectar_y(b.x, b.z, b.y)    # pelota en el aire
        ours[f] = (sx_b, sy_b, sy_s)
    resumen("NUESTRA  ", np.arange(1, n + 1), ours[:, 0], ours[:, 1],
            ours[:, 2], np.zeros(n), np.zeros(n), cam)


if __name__ == "__main__":
    main()
