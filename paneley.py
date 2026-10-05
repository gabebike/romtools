"""
paneley.py - LA LEY DEL PANEO: CUANDO MUEVE LA CAMARA Y CUANTO.

POR QUE
=======
panedist.py dijo que el clon se mueve el 50% de los frames en vertical y el
original solo un 10-25%, y que los episodios del clon duran 107 frames y los
del original 8-15. Eso significa que la ZONA MUERTA y el limite estan mal, pero
no me sirve con que los cambie a ojo: habria que inventar numeros.

Lo que si se puede es medir la ley directamente. En los 1801 frames de "captura"
tengo las dos mitades en el mismo instante:

    la pantalla   ->  donde esta la pelota (el blob amarillo, se ve claro)
    las lineas    ->  cuanto se ha movido la camara (el metodo de panefino.py)

O sea que para cada frame hay un par (donde esta la pelota, cuanto se movio la
camara). Con 1801 pares se puede ver la relacion sin suponer nada.

LO QUE SE ESPERA
================
Una camara sensata tiene zona muerta: si la pelota esta en el centro, no se
mueve; si se sale, se mueve justo lo necesario. Si eso es lo que hace el
original, la relacion tiene que tener esta forma:

    |posicion de la pelota - centro| < ZONA   ->  paneo = 0
    fuera de la zona                          ->  paneo proporcional al exceso

Y en ese caso los percentiles se explican solos: el 90% de los frames en cero
porque la pelota casi siempre esta dentro de la zona, y los valores extremos
porque de vez en cuando se sale del todo.

LO QUE MIDE ESTE SCRIPT
=======================
1. Los 1801 pares (pelota, paneo), con el mismo filtro de limpieza que
   panefino.py, para no meter los frames basura.
2. El paneo en funcion de la posicion de la pelota, en bins de 4 px, que es
   como se ve la zona muerta si existe.
3. La zona muerta medida: el ancho de la banda en la que el paneo es 0.
4. La comprobacion de si la relacion es DETERMINISTA (poco residuo) o ruidosa.
   Si es determinista, la camara se copia con unaformula. Si es ruidosa, la
   camara depende de otra cosa y no se puede copiar solo con la pelota.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

CAPTURA = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')
FILAS_BAJO = [150, 156, 162, 168, 174, 180]
H_REF = 224


def bordes_subpixel(p):
    bg = float(np.median(p))
    hi = float(p.max())
    if hi - bg < 40:
        return []
    umbral = bg + (hi - bg) * 0.5
    c = []
    for i in range(len(p) - 1):
        a, b = p[i], p[i + 1]
        if (a < umbral) != (b < umbral):
            c.append(i + (umbral - a) / (b - a) if b != a else i)
    return c


def medir(img):
    """Devuelve (paneo_y, paneo_x, bx, by) o None si el frame es sucio."""
    H, W = img.shape[:2]
    r = img[:, :, 0].astype(int)
    g = img[:, :, 1].astype(int)
    b = img[:, :, 2].astype(int)

    # ---- paneo: borde superior de la pista
    blanco = np.all(img >= 250, axis=2)
    filas = [y for y in range(H) if blanco[y].sum() > W * 0.45]
    if len(filas) < 3:
        return None
    arriba = filas[0]

    # ---- paneo: laterales por subpixel
    iz, de = [], []
    for y in FILAS_BAJO:
        p = img[y].astype(np.float64).min(axis=1)
        c = bordes_subpixel(p)
        if len(c) < 2:
            continue
        iz.append(c[0])
        de.append(c[-1])
    if len(iz) < 3:
        return None
    sep = float(np.mean(de) - np.mean(iz))
    if not (206 <= sep <= 228):
        return None
    cen = (float(np.mean(iz)) + float(np.mean(de))) / 2

    # ---- la pelota: blob amarillo pequeno
    m = (b < 70) & (g > 150) & (r > 150)
    lab, n = ndimage.label(m)
    bx = by = None
    if n:
        mejor = None
        for i, sl in enumerate(ndimage.find_objects(lab), start=1):
            ys, xs = sl
            if xs.stop - xs.start > 7 or ys.stop - ys.start > 7:
                continue
            sub = lab[sl] == i
            k = int(sub.sum())
            if not (3 <= k <= 22):
                continue
            yy, xx = np.nonzero(sub)
            cx, cy = float(xx.mean() + xs.start), float(yy.mean() + ys.start)
            if mejor is None or k > mejor[0]:
                mejor = (k, cx, cy)
        if mejor:
            bx, by = mejor[1], mejor[2]

    return arriba - 48.0, cen - 127.5, bx, by


def main():
    frames = sorted(int(p.stem[1:]) for p in CAPTURA.glob('f*.png')
                     if p.stem[1:].isdigit())
    print(f'Leyendo {len(frames)} capturas...')
    filas = []
    for fr in frames:
        img = np.asarray(Image.open(CAPTURA / f'f{fr}.png').convert('RGB'))
        m = medir(img)
        if m:
            filas.append((fr, *m))
    print(f'frames con medicion limpia y pelota: '
          f'{sum(1 for f in filas if f[3] is not None)} de {len(filas)}')
    print()

    dy = np.array([f[1] for f in filas])
    dx = np.array([f[2] for f in filas])
    by = np.array([f[3] if f[3] is not None else np.nan for f in filas])
    bx = np.array([f[4] if f[4] is not None else np.nan for f in filas])
    ok = ~np.isnan(by)
    dy, dx, by, bx = dy[ok], dx[ok], by[ok], bx[ok]

    print('=' * 78)
    print('1. EL PANEO EN FUNCION DE DONDE ESTA LA PELOTA')
    print('=' * 78)
    print()
    print('   Bin de 4 px de altura de la pelota (la pantalla va de 0 a 224),')
    print('   con el paneo vertical medio de los frames de ese bin.')
    print()
    print(f'   {"y de la pelota":>16}{"n":>7}{"paneo y medio":>16}'
          f'{"paneo y min":>13}{"max":>7}')
    edges = np.arange(0, 232, 4)
    for lo, hi in zip(edges, edges[1:]):
        sel = (by >= lo) & (by < hi)
        if sel.sum() < 3:
            continue
        v = dy[sel]
        print(f'   {lo:>7}-{hi:<8}{sel.sum():>7}{v.mean():>16.2f}'
              f'{v.min():>13.1f}{v.max():>7.1f}')
    print()

    print('=' * 78)
    print('2. LA ZONA MUERTA, MEDIDA')
    print('=' * 78)
    print()
    for nom, pan, pos, lim in (('vertical', dy, by, 224), ('lateral', dx, bx, 256)):
        print(f'  paneo {nom}')
        print(f'    la pelota esta entre {pos.min():.0f} y {pos.max():.0f} px '
              f'(pantalla de {lim})')
        cero = np.abs(pan) < 0.5
        print(f'    frames con paneo cero: {cero.mean() * 100:.1f}%')
        if cero.any():
            print(f'    con paneo cero, la pelota esta entre '
                  f'{pos[cero].min():.0f} y {pos[cero].max():.0f}')
        if (~cero).any():
            print(f'    con la camara movida, la pelota esta entre '
                  f'{pos[~cero].min():.0f} y {pos[~cero].max():.0f}')
        cc = float(np.corrcoef(pos, pan)[0, 1])
        print(f'    correlacion posicion<->paneo: r = {cc:+.3f}')
        print()

    print('=' * 78)
    print('3. ¿ES DETERMINISTA?')
    print('=' * 78)
    print()
    print('   Si la camara solo depende de donde esta la pelota, entonces')
    print('   dados dos frames con la pelota en el mismo sitio el paneo tiene')
    print('   que ser el mismo. Se mide la dispersion del paneo dentro de cada')
    print('   bin de 4 px de la pelota.')
    print()
    print(f'   {"bin de la pelota":>18}{"n":>6}{"paneo medio":>13}'
          f'{"desviacion":>12}')
    tot, ntot = 0.0, 0
    for lo, hi in zip(edges, edges[1:]):
        sel = (by >= lo) & (by < hi)
        if sel.sum() < 8:
            continue
        v = dy[sel]
        sd = float(v.std())
        print(f'   {lo:>8}-{hi:<9}{sel.sum():>6}{v.mean():>13.2f}{sd:>12.2f}')
        tot += sd * sel.sum()
        ntot += sel.sum()
    print()
    print(f'   desviacion media ponderada dentro de un bin de 4 px: '
          f'{tot / max(1, ntot):.2f} px')
    print()
    print('   Si eso sale por debajo de 1.5 px, la relacion es basically')
    print('   determinista y la camara se puede copiar con la sola posicion de')
    print('   la pelota. Si sale de 4 px o mas, hay otra variable de por medio y')
    print('   la camara no se deriva solo de la pelota.')
    print()

    print('=' * 78)
    print('4. EL EPISODIO TIPICO')
    print('=' * 78)
    print()
    mov = np.abs(dy) >= 0.5
    cambios = np.diff(mov.astype(int))
    ini = np.nonzero(cambios == 1)[0] + 1
    fin = np.nonzero(cambios == -1)[0] + 1
    durs = [b - a for a, b in zip(ini, fin) if b > a]
    if durs:
        print(f'  episodios de paneo vertical: {len(durs)}')
        print(f'  duracion: minimo {min(durs)}, mediana '
              f'{int(np.median(durs))}, maximo {max(durs)} frames')
        print(f'  a 60 frames por segundo eso es de '
              f'{min(durs) / 60:.2f} a {max(durs) / 60:.2f} segundos')
        print()
        print('  los episodios mas largos:')
        largos = sorted(zip(ini, fin), key=lambda t: -(t[1] - t[0]))[:8]
        for a, b in largos:
            print(f'    duracion {b - a:3d} frames   paneo '
                  f'{dy[a]:+.0f} .. {dy[b - 1]:+.0f}')
    print()
    print('  Con episodes de 8 a 15 frames, la camara da un tirón corto y')
    print('  vuelve. NO es una camara que persigue de forma continua, y por')
    print('  eso el suavizado del clon no deberia ser suave: deberia ser un')
    print('  salto corto.')


if __name__ == '__main__':
    main()