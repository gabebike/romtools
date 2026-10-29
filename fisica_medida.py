"""Reconstruye la trayectoria 3D del balón y mide la física real del ROM.

Pantalla -> mundo con la proyección CALIBRADA del proyecto (camera.gd):
  z   = 111.23 - 81344 / (y_sombra + 613.8)
  x   = (x_balon - 128) / escala_x(z)
  h   = (y_sombra - y_balon) / k_altura(z)

Con (x, z, h) por frame se ajustan, por tramo de vuelo:
  gravedad (m/frame^2), velocidad horizontal, y el rebote (restitución).
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image

CARP = Path(r"K:\Documents\Mesen2\LuaScriptData\fisica2")
AMARILLO = (189, 173, 0)

U_RED = 111.23
C_VERT = 81344.0
Y_HOR = -613.8
ANCHO_REAL = 10.97
K_RED = 15.0 / 0.914
H_CAM = (C_VERT / U_RED) / K_RED


def y_suelo(z):
    return Y_HOR + C_VERT / (U_RED - z)


def z_de_y(y):
    return U_RED - C_VERT / (y - Y_HOR)


def sep(y):
    return 209.0 + 2.0 * math.floor((y - 127.0) / 10.0)


def k_alt(z):
    return (y_suelo(z) - Y_HOR) / H_CAM


def escala_x(z):
    return sep(y_suelo(z)) / ANCHO_REAL


def detectar(f):
    p = CARP / f"f{f:05d}.png"
    if not p.exists():
        return None
    im = np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)
    m = ((im[:, :, 0] == AMARILLO[0]) & (im[:, :, 1] == AMARILLO[1])
         & (im[:, :, 2] == AMARILLO[2]))
    ys, xs = np.nonzero(m)
    if len(xs) == 0 or len(xs) > 40:
        return None
    bx, by = float(xs.mean()), float(ys.mean())
    neg = (im.sum(axis=2) == 0)
    ys2, xs2 = np.nonzero(neg)
    sel = (np.abs(xs2 - bx) < 26) & (ys2 > by + 2) & (ys2 < by + 70)
    if sel.sum() < 3:
        return None
    # la sombra del balón es el cúmulo negro más cercano en x
    sx, sy = float(xs2[sel].mean()), float(ys2[sel].mean())
    return bx, by, sx, sy


def main():
    print(f"H_CAM={H_CAM:.2f} m  k_alt(0)={k_alt(0.0):.2f} px/m  "
          f"y_suelo(0)={y_suelo(0.0):.1f}")
    print("\nframe   x_px   y_px   xs    ys     z      x_m    h_m   vx    vz")
    datos = {}
    for f in range(2645, 2800):
        d = detectar(f)
        if d is None:
            continue
        bx, by, sx, sy = d
        z = z_de_y(sy)
        x = (bx - 128.0) / escala_x(z)
        h = (sy - by) / k_alt(z)
        datos[f] = (bx, by, sx, sy, z, x, h)
        if f % 2 == 0:
            print(f"{f:5d} {bx:6.1f} {by:6.1f} {sx:6.1f} {sy:6.1f} "
                  f"{z:6.2f} {x:6.2f} {h:6.2f}")

    fs = sorted(datos)
    print(f"\n{len(fs)} frames reconstruidos")

    # solo frames con sombra dentro de la pista visible (si no, z está fuera de rango)
    validos = [f for f in fs if 60.0 < datos[f][3] < 200.0]

    # tramos de vuelo: rachas contiguas de frames válidos
    tramos, act = [], []
    for i, f in enumerate(validos):
        if act and f != act[-1] + 1:
            if len(act) >= 10:
                tramos.append(act)
            act = []
        act.append(f)
    if len(act) >= 10:
        tramos.append(act)

    print(f"\n{len(tramos)} tramos válidos (sombra dentro de la pista)")
    gs = []
    for tr in tramos:
        hs = np.array([datos[f][6] for f in tr])
        zs = np.array([datos[f][4] for f in tr])
        xs = np.array([datos[f][5] for f in tr])
        if hs.max() < 1.0:
            continue
        t = np.arange(len(tr), dtype=float)
        idx = np.nonzero(hs > 0.15 * hs.max())[0]
        if len(idx) < 8:
            continue
        cc = np.polyfit(t[idx], hs[idx], 2)
        g = -2 * cc[0]
        r = hs[idx] - np.polyval(cc, t[idx])
        vz = np.polyfit(t[idx], zs[idx], 1)[0]
        vx = np.polyfit(t[idx], xs[idx], 1)[0]
        gs.append(g)
        print(f"  F{tr[0]}..F{tr[-1]} ({len(tr)}f): h_max {hs.max():.2f} m  "
              f"g {g:+.5f} m/f^2 ({g*3600:5.2f} m/s^2)  "
              f"resid {np.abs(r).max():.3f} m  vx {vx:+.3f} vz {vz:+.3f} m/f")

    if gs:
        g = float(np.median(gs))
        print(f"\ngravedad mediana de {len(gs)} arcos: {g:.5f} m/frame^2 = "
              f"{g*3600:.2f} m/s^2 ({g*3600/9.80665:.2f} g)")


if __name__ == "__main__":
    main()
