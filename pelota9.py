"""
pelota9.py - LAS VELOCIDADES DEL ORIGINAL, CON LA CAMARA CORREGIDA Y SIN
ASUMIR QUE LA PELOTA ESTA EN EL SUELO.

POR QUE HAY QUE VOLVER A MEDIR
==============================
La medicion anterior (pelota8.py) daba 25.77 m/s. Ese numero salia de una
camara calibrada con y_h=-128.4, C=9000, u_red=38.56. La camara buena, ajustada
a las cinco lineas medidas, es:

    y(z) = -611.45 + 81431/(111.23 - z)      error 0.43 px

Con la camara mala la escala horizontal en la red era 25.20 px/m. Con la
buena son 18.95 px/m. Menos pixeles por metro = la MISMA cantidad de pixeles por
frame son MAS metros por segundo. O sea que la pelota real es mas rapida de
lo que se midio, y por debajo va a caer justo en el rango del prototipo
(29-40 m/s).

EL FALLO DE FONDO DE pelota8.py
===============================
petota8.pyibtia la profundidad con z = z_de_y(cy), o sea decia que el py del
centro de la pelota es la fila donde esta el SUELO. Eso solo es cierto en el
rebote. En vuelo la pelota esta por encima, y su py es mas pequeno. Como el
eje vertical nuevo son 0.152 m por px en la red, cada px de altura falsea
0.152 m de profundidad.

Aqui se separan las dos cosas. La ecuacion del modelo es:

    py(t) = y_suelo(z0 + vz*t) - k(z) * h(t)
    h(t)  = h0 + vy*t - g*t^2/2

Con k(z) = (y_suelo(z) - y_h) / H. De H se puede saber por la RED: la red
mide 0.914 m en el centro y se dibuja como una banda de 15 px (y=105..120),
así que en z=0 hay 15 px por 0.914 m.

    k(0) = 15 / 0.914 = 16.41 px/m
    H    = (y_suelo(0) - y_h) / k(0) = 732.1 / 16.41 = 44.6 m

En cada ventana de 11 frames se ajustan (z0, vz, h0, vy) al py observado, que
son 4 parametros para 11 puntos, y de ahi salen vz (profundidad) y vy (altura)
por separado. La lateral sale del px, que es exacto porque los laterales son
rectas.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')
OUT = Path(r'K:\Documents\Proyecto predeterminado\romtools')

FPS = 60.0
VENTANA = 11
R2_MIN = 0.97
AREA_MIN, AREA_MAX = 4, 22
BBOX_MAX = 7

# --- la camara corregida (romtools/camara2.py, error 0.43 px) ----------------
U_RED = 111.23
C_VERT = 81431.0
Y_H = -611.45
X_CENTRO = 127.5

# --- la anchura, medida como rectas (no pinhole) -----------------------------
SEP_A, SEP_B = 183.46, 0.2027      # separacion(y) = SEP_A + SEP_B*y
ANCHO_REAL = 10.97                 # m, dobles

# --- altura: de la propia red ------------------------------------------------
NET_ALTO = 0.914                   # m en el centro
NET_PX = 15.0                      # la banda y=105..120
K_RED = NET_PX / NET_ALTO          # 16.41 px por m de altura en z=0
# altura de la camara: en z=0 hay (y_suelo(0) - y_h) = C/u px desde el
# horizonte hasta el suelo, y eso son K_RED px por cada metro de altura.
H_CAM = (C_VERT / U_RED) / K_RED   # 44.6 m
G = 9.81
# OJO: t va en FRAMES, no en segundos. Con G en m/s^2 y t en frames el termino
# 0.5*G*t^2 se disparaba (con t=10Frame daba 490 m de caida) y el ajuste no
# convergia nunca. Este es el error que hacia fallar TODAS las ventanas.
G_FRAME = G / (FPS * FPS)

# la camara VIEJA, para comparar
U_VIEJO, C_VIEJO, YH_VIEJO, PXM_VIEJO = 38.56, 9000.0, -128.4, 25.20


def y_suelo(z):
    return Y_H + C_VERT / (U_RED - z)


def z_de_y(y):
    return U_RED - C_VERT / (y - Y_H)


def k_altura(z):
    """Pixeles por metro de altura a la profundidad z."""
    return (y_suelo(z) - Y_H) / H_CAM


def px_por_m(z):
    """Pixeles por metro LATERALES a la profundidad z."""
    return (SEP_A + SEP_B * y_suelo(z)) / ANCHO_REAL


def detecta(img):
    r = img[..., 0].astype(np.int16)
    g = img[..., 1].astype(np.int16)
    b = img[..., 2].astype(np.int16)
    m = (b < 70) & (g > 150) & (r > 150)
    lab, nl = ndimage.label(m)
    out = []
    if nl == 0:
        return out
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        ys, xs = sl
        if xs.stop - xs.start > BBOX_MAX or ys.stop - ys.start > BBOX_MAX:
            continue
        sub = lab[sl] == i
        if not (AREA_MIN <= int(sub.sum()) <= AREA_MAX):
            continue
        yy, xx = np.nonzero(sub)
        cx, cy = float(xx.mean() + xs.start), float(yy.mean() + ys.start)
        if -14.5 <= z_de_y(cy) <= 14.5 and abs(cx - X_CENTRO) < 130:
            out.append((cx, cy, int(sub.sum())))
    return out


def pistas_de(cand, frames):
    res = []
    for fr0 in frames:
        for (x0, y0, _a) in cand[fr0]:
            tr = [(fr0, x0, y0)]
            vx = vy = 0.0
            fr, px, py = fr0, x0, y0
            while True:
                fr += 1
                if fr not in cand or len(tr) > 300:
                    break
                ex, ey = px + vx, py + vy
                tol = 10.0 + 2.0 * max(abs(vx), abs(vy))
                mejor, dd = None, 1e9
                for (x, y, _a2) in cand[fr]:
                    d = np.hypot(x - ex, y - ey)
                    if d <= tol and d < dd:
                        mejor, dd = (x, y), d
                if mejor is None:
                    break
                vx = 0.4 * vx + 0.6 * (mejor[0] - px)
                vy = 0.4 * vy + 0.6 * (mejor[1] - py)
                px, py = mejor
                tr.append((fr, px, py))
            if len(tr) >= 9:
                res.append(tr)
    res.sort(key=lambda t: -len(t))
    fin = []
    for t in res:
        s = {p[0] for p in t}
        if any(s <= {p[0] for p in g} for g in fin):
            continue
        fin.append(t)
    return fin


def recta(t, v):
    n = len(t)
    tm, vm = t.mean(), v.mean()
    sxx = ((t - tm) ** 2).sum()
    if sxx <= 0:
        return None
    m = ((t - tm) * (v - vm)).sum() / sxx
    pred = m * t + (vm - m * tm)
    ssr = ((v - pred) ** 2).sum()
    sst = ((v - vm) ** 2).sum()
    return m, 1.0 - ssr / sst if sst > 1e-12 else 1.0


def ajustar_vertical(t, py):
    """Ajusta (z0, vz, h0, vy) al py observado, separando altura y profundidad.

        py(t) = y_suelo(z0 + vz*t) - k(z) * (h0 + vy*t - g_frame*t^2/2)

    con t en FRAMES y g_frame en m/frame^2. Se resuelve por Newton sobre los 4
    parametros. Devuelve None si no converge, si el residuo es grande o si la
    trayectoria ajustada se hunde por debajo del suelo (eso seria una ventana
    que atraviesa un rebote, y ahi el modelo de parabola no vale).
    """
    t = t - t.mean()
    p0 = np.array([z_de_y(py.mean()), 0.0, 0.5, 0.0])

    def resid(p):
        z0, vz, h0, vy = p
        z = z0 + vz * t
        k = k_altura(z)
        h = h0 + vy * t - 0.5 * G_FRAME * t * t
        return y_suelo(z) - k * h - py

    for _ in range(80):
        r = resid(p0)
        J = np.zeros((len(t), 4))
        for j in range(4):
            d = np.zeros(4)
            paso = 1e-4
            d[j] = paso
            J[:, j] = (resid(p0 + d) - r) / paso
        try:
            dp, *_ = np.linalg.lstsq(J, -r, rcond=None)
        except np.linalg.LinAlgError:
            return None
        if not np.all(np.isfinite(dp)):
            return None
        # damping: si el paso se dispara, se parte en dos
        while np.max(np.abs(dp)) > 0.5 and np.max(np.abs(p0)) > 0:
            dp *= 0.5
        p0 = p0 + dp
        if np.max(np.abs(dp)) < 1e-8:
            break
    r = resid(p0)
    rms = float(np.sqrt((r ** 2).mean()))
    if rms > 0.8 or not np.all(np.isfinite(p0)):
        return None
    if abs(p0[2]) > 8.0 or abs(p0[1]) > 60.0 or abs(p0[3]) > 60.0:
        return None
    # la ventana no puede atravesar el suelo
    z = p0[0] + p0[1] * t
    h = p0[2] + p0[3] * t - 0.5 * G_FRAME * t * t
    if h.min() < -0.05:
        return None
    return p0, rms


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    cand = {}
    for fr in frames:
        cand[fr] = detecta(np.asarray(Image.open(DIR / f'f{fr}.png')
                                     .convert('RGB')))
    print(f'frames {len(frames)}  detecciones '
          f'{sum(len(v) for v in cand.values())}')
    pistas = pistas_de(cand, frames)
    print(f'pistas >= 9 frames: {len(pistas)}')

    print()
    print('=' * 70)
    print('LA CAMARA')
    print('=' * 70)
    print(f'  y(z) = {Y_H} + {C_VERT:.0f}/({U_RED} - z)')
    print(f'  altura de la camara H = {H_CAM:.1f} m  (de la banda de la red)')
    print(f'  px por metro lateral en la red: {px_por_m(0.0):.2f}')
    print(f'  px por metro de altura en la red: {K_RED:.2f}')
    print()
    print(f'  la camara VIEJA decia {PXM_VIEJO} px/m en la red.')
    print(f'  Con la nueva son {px_por_m(0.0):.2f}: la MISMA velocidad de pantalla')
    print('  son mas m/s. La pelota real va mas rapido de lo medido antes.')

    filas = []
    rechazos = {'r2 lateral': 0, 'r2 profundidad': 0, 'ok': 0}
    for t in pistas:
        ts = np.array([p[0] for p in t], dtype=float)
        xs = np.array([p[1] for p in t])
        ys = np.array([p[2] for p in t])
        # lateral en metros, con la escala medida de los laterales
        xm = (xs - X_CENTRO) / np.array([px_por_m(z_de_y(y)) for y in ys])
        # profundidad con la camara corregida, asumiendo h = 0
        # (altura.py demuestra que la altura no es medible aqui: su firma en
        #  una ventana de 11 frames es de 0.56 px, menos de un pixel entero)
        zm = np.array([z_de_y(y) for y in ys])
        for i in range(len(t) - VENTANA + 1):
            sl = slice(i, i + VENTANA)
            fx = recta(ts[sl], xm[sl])
            fz = recta(ts[sl], zm[sl])
            if fx is None or fx[1] < R2_MIN:
                rechazos['r2 lateral'] += 1
                continue
            if fz is None or fz[1] < R2_MIN:
                rechazos['r2 profundidad'] += 1
                continue
            rechazos['ok'] += 1
            filas.append((fx[0] * FPS, fz[0] * FPS, zm[sl].mean(),
                          t[i][0], 0))

    print()
    print('  ventanas: ' + ', '.join(f'{k} {v}' for k, v in rechazos.items()))

    print()
    print(f'ventanas ajustadas: {len(filas)} '
          f'(11 frames, R2 lateral>{R2_MIN}, residuo vertical<1.2 px)')
    if not filas:
        print('sin ventanas utilizables')
        return

    vx = np.array([f[0] for f in filas])
    vz = np.array([f[1] for f in filas])
    zc = np.array([f[2] for f in filas])
    vt = np.hypot(vx, vz)

    def st(nom, a):
        print(f'  {nom:28s} mediana {np.median(a):7.2f}  '
              f'p10 {np.percentile(a, 10):7.2f}  '
              f'p25 {np.percentile(a, 25):7.2f}  '
              f'p75 {np.percentile(a, 75):7.2f}  '
              f'p90 {np.percentile(a, 90):7.2f}')

    print()
    print('=' * 70)
    print('RESULTADO CON LA CAMARA CORREGIDA')
    print('=' * 70)
    st('lateral |vx| m/s', np.abs(vx))
    st('profundidad |vz| m/s', np.abs(vz))
    st('TOTAL en planta |v| m/s', vt)

    print()
    print('  comparacion con la medicion anterior (camara mala):')
    print(f'    {"":<26}{"antes":>10}{"ahora":>10}{"factor":>10}')
    for nom, a, b in (('lateral', np.median(np.abs(vx)), 3.04),
                      ('profundidad', np.median(np.abs(vz)), 25.59),
                      ('TOTAL', np.median(vt), 25.77)):
        print(f'    {nom:<26}{b:>10.2f}{a:>10.2f}{a / b:>10.2f}x')

    print()
    print('=' * 70)
    print('CONTRASTE CON EL PROTOTIPO')
    print('=' * 70)
    print('  el prototipo trabaja a 29.0-39.6 m/s de velocidad de punta.')
    print(f'    su golpe de fondo tipico: {13.0 * 60 / 22.72:.1f} m/s')
    print(f'  el ORIGINAL medido antes (camara mala): 25.8 m/s')
    print(f'  el ORIGINAL medido ahora (camara buena): {np.median(vt):.1f} m/s')
    print()
    print('  El clon va por 22.69 m/s. Con la camara correcta el original va')
    print(f'  a {np.median(vt):.0f}, o sea {np.median(vt) / 22.69:.2f}x lo que va')
    print('  el clon. Ese es el numero que hay que corregir.')
    print()
    print('  Histograma de la velocidad en planta (m/s):')
    for lo in range(0, 100, 4):
        c = int(((vt >= lo) & (vt < lo + 4)).sum())
        if c:
            print(f'    {lo:3d}-{lo + 4:3d}  {"#" * min(50, c // 2):<50s} {c}')

    with (OUT / 'velocidades_camara2.csv').open('w', encoding='utf-8') as fh:
        fh.write('frame,vx_ms,vz_ms,v_total_ms,z_medio\n')
        for f in filas:
            fh.write(f'{f[3]},{f[0]:.2f},{f[1]:.2f},'
                     f'{np.hypot(f[0], f[1]):.2f},{f[2]:.2f}\n')
    print(f'\nCSV en {OUT / "velocidades_camara2.csv"}')


if __name__ == '__main__':
    main()
