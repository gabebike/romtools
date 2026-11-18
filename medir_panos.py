#!/usr/bin/env python3
"""Mide el paneo (dx, dy) de cada frame del volcado nocturno (m7probe t*.png).

Validado contra la teoria de la pista (paneo 0 = damero en filas 104-117,
linea de fondo en 47, red en 103, y muro del fondo del mundo arrancando en
la fila 303 cuando el paneo es profundo). La medida NO usa los registros de
m7scroll.txt: los paneos positivos fuertes (+3..+42) no existen en los
registros de capa (se re-mapea el tilemap, no se hace scroll), un hallazgo
confirmado comparando los dos.

dy: corridas brillantes anchas en x40..216. Sus filas son {47,78,103,163,205}
    + dy; la moda de las diferencias da dy.
    - Sin corridas (damero fuera de pantalla, dy < -104): se usa el techo del
      muro gris (mundo 303): dy = techo_gris - 303.
dx: en cascada de tres anclas:
    1. perfil de columna del damero (columnas con damero a sus filas),
       correlado con el de t00400 (paneo 0), con solape parcial;
    2. si el damero no esta en pantalla (dy < -104), el PERFIL DEL MURO
       (mundo 305..360) correlado con el de t01080, cuyo dx=-113 esta
       validado a mano por el extent de la linea de 163. El muro tiene
       estructura horizontal persistente (pilar en mundo 248..252) y da
       r=1.000 en todos los frames profundos medidos: ademas, a
       diferencia de la linea de 163, una figura que tape una fila no
       mueve el perfil (fue lo que encontro los artefactos -139/-137 de
       t1213-1219: un juez de linea apagaba la linea 163 y el ajuste, casi
       degenerado, se iba a -139; el muro dio -93, la continuacion suave
       de la traza);
    3. en ultimo caso la linea de servicio (mundo 163), que queda como
       cross-check.

Salida: salida/panos.csv (frame, dx, dy) y validacion por consola.
"""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
from PIL import Image

CAP = Path(r"R:\Documents\Mesen2\LuaScriptData\m7probe")
SALIDA = Path(__file__).resolve().parent / "salida"
REF = 400                     # frame de referencia (paneo 0, verificado == orig400)
BANDA_BASE = (104, 117)       # filas del damero a paneo 0
FILAS_BASE = (47, 78, 103, 163, 205)
MUNDO_MURO = 303              # primera fila gris del muro inferior nocturno
MUNDO_COSTURA = 128           # costura vertical del muro (columna)
N = 2400
M7_DX_REF, M7_DY_REF = -113, -158   # t01080, dx validado a mano (extent l163)


def cargar(n: int) -> np.ndarray:
    return np.asarray(Image.open(CAP / ("t%05d.png" % n)).convert("RGB")).astype(int)


def brillante(a: np.ndarray) -> np.ndarray:
    return (a.min(axis=2) > 130) & (a.max(axis=2) - a.min(axis=2) < 45)


def damero_mask(a: np.ndarray) -> np.ndarray:
    oliva = (abs(a[:, :, 0] - 74) < 10) & (abs(a[:, :, 1] - 82) < 10) & (abs(a[:, :, 2] - 49) < 10)
    azulc = (abs(a[:, :, 0] - 140) < 10) & (abs(a[:, :, 1] - 148) < 10) & (a[:, :, 2] > 230)
    return oliva | azulc


def medir_dy(a: np.ndarray) -> tuple[int, str] | None:
    br = brillante(a)
    conteo = br[:, 40:216].sum(axis=1)
    filas = [y for y in range(224) if conteo[y] > 40]
    diffs: list[int] = []
    for y in filas:
        diffs += [y - b for b in FILAS_BASE if abs(y - b) <= 170]
    if diffs:
        vals, cnts = np.unique(diffs, return_counts=True)
        dy = int(vals[np.argmax(cnts)])
        if int(cnts.max()) >= 2:
            return dy, "filas"
    # damero visible: filas 104..117 + dy
    m = damero_mask(a)
    por_fila = m.sum(axis=1)
    ys = np.nonzero(por_fila > 40)[0]
    if len(ys):
        return int(ys.min()) - BANDA_BASE[0], "damero"
    # techo del muro gris (mundo 303)
    gris = (abs(a[:, :, 0] - 123) < 14) & (abs(a[:, :, 1] - 123) < 14) & (abs(a[:, :, 2] - 123) < 14)
    ancho = gris[:, 40:216].sum(axis=1)
    for y in range(224):
        if ancho[y] > 80:
            return y - MUNDO_MURO, "muro"
    return None


def perfil_damero(a: np.ndarray, dy: int) -> np.ndarray | None:
    y0, y1 = BANDA_BASE[0] + dy, BANDA_BASE[1] + dy + 1
    if y0 < 0 or y1 > 224:
        return None
    return damero_mask(a[y0:y1, :]).sum(axis=0).astype(float)


def perfil_linea163(a: np.ndarray, dy: int) -> np.ndarray | None:
    """Perfil brillante de la linea de SERVICIO de cerca (mundo 163) a paneo dy.

    Es el mejor ancla horizontal cuando el damero no esta en pantalla
    (dy < -104): su extent medido en t00400 es [19..234] (distintivo,
    std > 0) y su fila 163+dy cae siempre en [4..205] para el rango real
    de paneos, o sea siempre visible.  NO vale la linea de 205: es lavender
    (181,181,198) de borde a borde (std = 0) y no correlaciona.
    """
    y = 163 + dy
    if y < 0 or y > 223:
        return None
    br = (a[y, :].min(axis=1) > 130) & (a[y, :].max(axis=1) - a[y, :].min(axis=1) < 45)
    return br.astype(float)


def correlar(q: np.ndarray, pref: np.ndarray, umbral: float) -> tuple[int, int] | None:
    """Correlacion binaria con solape parcial; devuelve (dx, solape)."""
    if q.max() == 0:
        return None
    mejor = None
    for dx in range(-140, 141):
        x0 = max(0, dx)
        x1 = min(256, 256 + dx)
        p = pref[x0 - dx:x1 - dx]
        s = q[x0:x1]
        solape = x1 - x0
        if solape < 110:
            continue
        if p.std() == 0 or s.std() == 0:
            continue
        r = float(np.corrcoef(p, s)[0, 1])
        if mejor is None or r > mejor[0]:
            mejor = (r, dx, solape)
    if mejor and mejor[0] > umbral:
        return mejor[1], mejor[2]
    return None


def perfil_muro(a: np.ndarray, dy: int, wy0: int = 305,
                wy1: int | None = None) -> np.ndarray | None:
    """Perfil de columna del MURO inferior nocturno en su fila de mundo.

    Media de los pixeles de las filas de mundo [wy0..wy1] que caen en pantalla
    (fila de mundo w -> pantalla w + dy). wy1 por defecto: la ultima fila de
    mundo visible (223 - dy), cortada en 360.  El muro tiene estructura
    horizontal persistente (el pilar de mundo 248..252, las bandas de gris, el
    zocalo): std del perfil ~3,6 y correlacion r=1.000 contra t01080 en todos
    los frames profundos medidos.
    """
    if wy1 is None:
        wy1 = min(360, 223 - dy)
    y0, y1 = wy0 + dy, wy1 + dy
    if y0 < 0 or y1 > 223 or y1 - y0 < 10:
        return None
    return a[y0:y1 + 1].astype(float).mean(axis=(0, 2))


def correlar_real(q: np.ndarray, pref: np.ndarray, umbral: float,
                  rango: int = 80) -> tuple[int, float] | None:
    """Correlacion de perfiles REALES (no binarios) con solape parcial."""
    mejor = None
    for dx in range(-rango, rango + 1):
        x0 = max(0, dx)
        x1 = min(256, 256 + dx)
        p = pref[x0 - dx:x1 - dx]
        s = q[x0:x1]
        if p.std() < 1e-6 or s.std() < 1e-6:
            continue
        r = float(np.corrcoef(p, s)[0, 1])
        if np.isnan(r):
            continue
        if mejor is None or r > mejor[0]:
            mejor = (r, dx)
    if mejor and mejor[0] > umbral:
        return mejor[1], mejor[0]
    return None


def medir_dx(a: np.ndarray, pref: np.ndarray, ref_muro: np.ndarray,
             pref_l163: np.ndarray, dy: int) -> tuple[int, str] | None:
    """Damero; si no, el perfil del muro; en ultimo caso la linea de 163."""
    q = perfil_damero(a, dy)
    if q is not None and q.max() > 0:
        r = correlar(q, pref, 0.55)
        if r is not None:
            return r[0], "damero"
    # el muro: MISMA ventana de filas de mundo en el frame y en la referencia
    wy1 = min(360, 223 - dy)
    pm = perfil_muro(a, dy, 305, wy1)
    pr = perfil_muro(ref_muro, M7_DY_REF, 305, wy1)
    if pm is not None and pr is not None:
        r = correlar_real(pm, pr, 0.90)
        if r is not None:
            return r[0] + M7_DX_REF, "muro"
    q2 = perfil_linea163(a, dy)
    if q2 is not None:
        r = correlar(q2, pref_l163, 0.45)
        if r is not None:
            return r[0], "l163"
    return None


def medir_dx_muro(a: np.ndarray) -> tuple[int, int] | None:
    """Costura vertical gris del muro (mundo 128): columna con muchos grises."""
    gris = (abs(a[:, :, 0] - 123) < 14) & (abs(a[:, :, 1] - 123) < 14) & (abs(a[:, :, 2] - 123) < 14)
    # restringir a la zona baja (muro visible con paneo profundo)
    z = gris[120:224, :]
    col = z.sum(axis=0)
    if col.max() < 30:
        return None
    x = int(np.argmax(col))
    return x - MUNDO_COSTURA, int(col.max())


def main() -> None:
    ref = cargar(REF)
    pref = perfil_damero(ref, 0)
    assert pref is not None and pref.max() > 0
    pref_l163 = perfil_linea163(ref, 0)
    assert pref_l163 is not None and pref_l163.max() > 0
    ref_muro = cargar(1080)        # dx=-113 validado a mano -> ancla del muro
    SALIDA.mkdir(exist_ok=True)
    filas = []
    n_dam = n_dy = n_l205 = n_mur = 0
    for n in range(1, N + 1):
        a = cargar(n)
        dyi = medir_dy(a)
        dx = None
        fuente_dx = "-"
        if dyi is not None:
            dy, fuente = dyi
            n_dy += 1
            if perfil_damero(a, dy) is not None:
                n_dam += 1
            pd = medir_dx(a, pref, ref_muro, pref_l163, dy)
            if pd is not None:
                dx, fuente_dx = pd
                if fuente_dx == "l163":
                    n_l205 += 1
                elif fuente_dx == "muro":
                    n_mur += 1
            else:
                pm = medir_dx_muro(a)
                if pm is not None:
                    dx = pm[0]
                    fuente_dx = "costura"
        else:
            dy, fuente = None, "-"
        filas.append({"frame": n, "dx": "" if dx is None else dx,
                      "dy": "" if dy is None else dy, "fuente_dy": fuente,
                      "fuente_dx": fuente_dx})
    with open(SALIDA / "panos.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["frame", "dx", "dy", "fuente_dy", "fuente_dx"])
        w.writeheader()
        w.writerows(filas)
    # validacion
    for n in (REF, 60, 66, 70, 76, 90, 1044, 1066, 1080, 1120, 1200, 1700, 1750, 1900, 2200):
        f = filas[n - 1]
        print("t%05d  dx=%s dy=%s (%s/%s)" % (n, f["dx"], f["dy"], f["fuente_dy"], f["fuente_dx"]))
    dxs = [int(f["dx"]) for f in filas if f["dx"] != ""]
    dys = [int(f["dy"]) for f in filas if f["dy"] != ""]
    print("dx: n=%d rango [%d, %d]  (damero=%d, muro=%d, l163=%d, costura=%d)"
          % (len(dxs), min(dxs), max(dxs), n_dam, n_mur, n_l205,
             sum(1 for f in filas if f["fuente_dx"] == "costura")))
    print("dy: n=%d rango [%d, %d]  (dy con damero visible=%d)" % (len(dys), min(dys), max(dys), n_dam))
    print("guardado:", SALIDA / "panos.csv")


if __name__ == "__main__":
    main()
