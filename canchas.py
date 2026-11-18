"""
canchas.py - las dimensiones de la pista del original, medidas y no supuestas.

Que se sabe ya (medido antes):
  * La camara NO se mueve: la pista ocupa 158 px de alto en las 1801 capturas.
  * Aparecen 5 lineas horizontales-blancas en fracciones de la altura
    0.00 / 0.20 / 0.35 / 0.74 / 1.00.
  * La proyeccion que se habia calibrado (y = y_h + C/(u_red - z)) situaba
    las lineas de servicio en 0.138 y 0.642, que NO son 0.20 y 0.74.
    O la proyeccion no es un pinhole, o esas dos lineas no son las de servicio.

Este script saca, en pixels exactos:
  1. La fila de cada linea blanca (con umbral bajo, por si hay mas de 5).
  2. El ancho REAL de la pista en cada linea: la tirada mas larga de blanco,
     que es la linea de fondo con sus dos laterales, no la pantalla entera.
  3. La separacion lateral en cada linea, en pixeles.

Con eso se puede comprobar si una unica proyeccion explica las cinco lineas,
y de ahi salen las medidas de la pista.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'R:\Documents\Mesen2\LuaScriptData\captura')
UMBRAL = 0.45


def medir(img):
    H, W = img.shape[:2]
    blanco = np.all(img >= 250, axis=2)
    filas = blanco.sum(axis=1)
    grupos = []
    for y in range(H):
        if filas[y] > W * UMBRAL:
            if grupos and y - grupos[-1][1] <= 2:
                grupos[-1][1] = y
            else:
                grupos.append([y, y])
    return grupos, blanco, W, H


def tirada_mas_larga(fila):
    """Tirada contigua mas larga de pixeles blancos (tolera huecos de 2)."""
    xs = np.nonzero(fila)[0]
    if not len(xs):
        return None
    mejor = (xs[0], xs[0])
    ini = prev = xs[0]
    for x in xs[1:]:
        if x - prev > 3:
            if prev - ini > mejor[1] - mejor[0]:
                mejor = (ini, prev)
            ini = x
        prev = x
    if prev - ini > mejor[1] - mejor[0]:
        mejor = (ini, prev)
    return mejor


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    paso = max(1, len(frames) // 200)
    sel = frames[::paso][:200]
    print(f'capturas: {len(frames)}  muestreadas: {len(sel)}')
    print(f'umbral de linea: {UMBRAL:.0%} del ancho')

    acumulado = []  # lista de dicts
    for fr in sel:
        img = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'))
        grupos, blanco, W, H = medir(img)
        if len(grupos) < 5:
            continue
        filas = [ (g[0] + g[1]) / 2 for g in grupos[:5] ]
        anchos = []
        for g in grupos[:5]:
            fila = blanco[g[0]:g[1] + 1].any(axis=0)
            t = tirada_mas_larga(fila)
            anchos.append((t[0], t[1], t[1] - t[0] + 1) if t else (0, 0, 0))
        acumulado.append(dict(fr=fr, filas=filas, anchos=anchos))

    if not acumulado:
        print('sin capturas con 5 lineas')
        return

    print()
    print('=== las 5 lineas, en pixeles exactos ===')
    print(f'{"linea":<18}{"y mediana":>10}{"y min":>8}{"y max":>8}')
    nombres = ['fondo lejano', 'linea 2', 'RED (linea 3)', 'linea 4', 'fondo cercano']
    filas = np.array([d['filas'] for d in acumulado])
    for i, nom in enumerate(nombres):
        c = filas[:, i]
        print(f'{nom:<18}{int(np.median(c)):>10}{int(c.min()):>8}{int(c.max()):>8}')

    print()
    print('=== ancho de la pista en cada linea (tirada mas larga de blanco) ===')
    print(f'{"linea":<18}{"x0":>7}{"x1":>7}{"ancho":>8}{"medio":>8}')
    for i, nom in enumerate(nombres):
        x0 = np.median([d['anchos'][i][0] for d in acumulado])
        x1 = np.median([d['anchos'][i][1] for d in acumulado])
        an = np.median([d['anchos'][i][2] for d in acumulado])
        print(f'{nom:<18}{int(x0):>7}{int(x1):>7}{int(an):>8}'
              f'{(x0 + x1) / 2:>8.1f}')

    y = np.median(filas, axis=0)
    an = np.median([[d['anchos'][i][2] for i in range(5)] for d in acumulado], axis=0)
    centro = np.median([[(d['anchos'][i][0] + d['anchos'][i][1]) / 2
                         for i in range(5)] for d in acumulado], axis=0)

    print()
    print('=== comprobacion: una sola proyeccion puede explicar las 5 lineas? ===')
    print('Si la camara es un pinhole, y = yh + C/(u - z), entonces el punto')
    print('medio del campo (la fila de la red) cumple esta condicion que no')
    print('depende de C ni de la escala:')
    print()
    print('   2/(y_red - yh) = 1/(y_fondo_lejano - yh) + 1/(y_fondo_cerca - yh)')
    print()
    print('   de donde sale yh. Luego se comprueba si las otras dos lineas')
    print('   quedan SIMETRICAS respecto de la red, como en una pista real.')
    print()

    # resolver yh por busqueda: la condicion de simetria de los fondos
    yh = resolver_simetricos(y[0], y[2], y[4])
    if yh is None:
        print('   no hay yh que simetrice los dos fondos (el modelo pinhole falla)')
    else:
        print(f'   yh = {yh:.2f} px')
        z = np.array([(1 / (y[2] - yh) - 1 / (yi - yh)) for yi in y])
        zz = z / z[4]  # normaliza: fondo cercano = +1
        print()
        print(f'   {"linea":<18}{"z / Z":>9}')
        for i, nom in enumerate(nombres):
            print(f'{nom:<18}{zz[i]:>9.3f}')
        print()
        print(f'   lineas de servicio a {abs(zz[1]):.3f} y {zz[3]:.3f} del fondo')
        print(f'   Una pista real los tiene a {6.40 / 11.885:.3f} (simetricos).')
        print(f'   Desviacion: {abs(abs(zz[1]) - zz[3]):.3f} del semilado.')
        if abs(abs(zz[1]) - zz[3]) > 0.05:
            print('   -> NO son simetricos: el modelo de pinhole NO encaja.')
            print('      O las lineas 2 y 4 no son las de servicio.')
        else:
            print('   -> Si encajan.')

    print()
    print('=== medidas de la pista a partir del ancho en pixeles ===')
    print('Si la linea 5 (fondo cercano) es la de fondo y el ancho real es')
    print('Ancho_real, entonces los pixeles por metro en la fila de fondo son')
    print('   px/m = ancho_px / Ancho_real')
    print('Con la regla oficial de tenis (dobles 10.97 m, simple 8.23 m):')
    for nom, ancho_real in (('dobles', 10.97), ('simple', 8.23)):
        ppm = an[4] / ancho_real
        print(f'   {nom:<7} ancho {ancho_real:5.2f} m -> {an[4]:5.1f} px  '
              f'-> {ppm:6.2f} px/m en el fondo cercano')
    print()
    print('Lo mismo en la fila del fondo lejano (mas lejos, menos px/m):')
    for nom, ancho_real in (('dobles', 10.97), ('simple', 8.23)):
        ppm = an[0] / ancho_real
        print(f'   {nom:<7} ancho {ancho_real:5.2f} m -> {an[0]:5.1f} px  '
              f'-> {ppm:6.2f} px/m en el fondo lejano')
    print()
    print(f'   estrechamiento real medido: {an[0] / an[4]:.3f}')
    print(f'   (la fila del fondo lejano se ve mas estrecha: {an[0]:.0f} < {an[4]:.0f})')

    print()
    print('=== el centro de la pista se desplaza? ===')
    for i, nom in enumerate(nombres):
        print(f'   {nom:<18} centro x = {centro[i]:6.1f}')
    print(f'   (si todos coinciden, la camara esta centrada; si no, mira de lado)')

    print()
    print('=== resumen de la altura ===')
    alto = y[4] - y[0]
    print(f'   la pista mide {alto:.0f} px de alto en pantalla')
    print(f'   con 158 px constantes en las 1801 capturas: camara fija')


def resolver_simetricos(y0, yr, y4):
    """yh tal que los dos fondos quedan a la misma distancia de la red."""
    mejor, mejor_err = None, 1e9
    t = -2000.0
    while t < 0.0:
        d = [1 / (y - t) for y in (y0, y4)]
        err = abs(2 / (yr - t) - d[0] - d[1])
        if err < mejor_err:
            mejor_err, mejor = err, t
        t += 0.05
    return mejor if mejor_err < 1e-4 else None


if __name__ == '__main__':
    main()
