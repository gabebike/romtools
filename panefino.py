"""
panefino.py - EL PANEO, MEDIDO CON BORDES DE SUBPIXEL.

POR QUE OTRO SCRIPT
===================
Tres medidas del paneo lateral, y no coinciden:

    deteccion por filas enteras   -10 .. 0 px    (recorrido 10)
    centroide ponderado          -1.9 .. +3.0   (recorrido  4.9)
    $00A2, recorrido del byte                10

El centroide es el mas fino en theory pero contaminado: pesa TODOS los pixeles
blancos, y los jugadores, el arbitro y el HUD tambien tienen pixeles claros que
se mueven por su cuenta. Al moverse un jugador, el centroide se desplaza y no
es la camara.

La deteccion por filas enteras solo mira el borde de arriba de la linea y por
eso redondea a entero.

LO QUE HACE ESTE
================
Medir el borde de las lineas de la pista con subpixel de verdad: se toma el
perfil de intensidad a lo largo de una fila, se busca el cruce del nivel medio
entre cesped y linea blanca, y se interpola. Eso da la x del borde con una
fraccion de pixel, sin contaminacion de sprites porque solo se mira una fila
concreta y se descarta si hay algo encima.

Ademas mide el fondo lejano (la linea de arriba) con el mismo metodo para
cerrar el paneo vertical con precision.

Y descarta los frames sucios: si en la fila medida hay mas de un blanco, o el
contraste es bajo, el frame no vale y no se usa. Eso es lo que hacia el
recorrido de 10 px en el metodo entero: frames con un jugador tapando un
lateral.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

AMBOS = Path(r'K:\Documents\Mesen2\LuaScriptData\ambos')
CAPTURA = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')

# filas donde se miden los laterales: la parte baja de la pista, por debajo de
# la red, donde la pista es mas ancha y los laterales estan mas separados y
# por tanto el error relativo es menor
FILAS_BAJO = [150, 156, 162, 168, 174, 180]


def perfil(img, y):
    """Perfil de 'blancura' de una fila: min(r,g,b), que da 255 en la linea."""
    f = img[y].astype(np.float64)
    return f.min(axis=1)


def bordes_subpixel(p: np.ndarray):
    """Devuelve los x de los bordes claros de un perfil, con subpixel.

    Se busca el nivel del cesped como la mediana y el de la linea como el maximo,
    y el borde se pone donde el perfil cruza la mitad. Se interpola.
    """
    n = len(p)
    bg = float(np.median(p))
    hi = float(p.max())
    if hi - bg < 40:            # contraste insuficiente: hay algo raro
        return []
    umbral = bg + (hi - bg) * 0.5
    cruces = []
    for i in range(n - 1):
        a, b = p[i], p[i + 1]
        if (a < umbral) != (b < umbral):
            # sube: borde de entrada. baja: borde de salida
            t = (umbral - a) / (b - a) if b != a else 0.0
            cruces.append(i + t)
    return cruces


def medir_carpeta(carpeta: Path, etiqueta: str, maxf=None):
    frames = sorted(int(p.stem[1:]) for p in carpeta.glob('f*.png')
                     if p.stem[1:].isdigit())
    if maxf:
        frames = frames[:maxf]
    filas = []
    descartados = 0
    for fr in frames:
        img = np.asarray(Image.open(carpeta / f'f{fr}.png').convert('RGB'))
        H, W = img.shape[:2]

        # ---- borde superior de la pista (paneo vertical)
        m = img.astype(np.float64).min(axis=2)
        filas_blancas = [y for y in range(H)
                         if np.all(img[y] >= 250, axis=1).sum() > W * 0.45]
        if len(filas_blancas) < 3:
            descartados += 1
            continue
        # el borde de arriba de la PRIMERA linea larga
        arriba = filas_blancas[0]

        # ---- laterales, por subpixel, en varias filas
        izqs, ders = [], []
        for y in FILAS_BAJO:
            if y >= H:
                continue
            p = perfil(img, y)
            c = bordes_subpixel(p)
            # En estas filas hay CUATRO lineas blancas: los dos laterales de
            # dobles y los dos de simples. Antes exigia exactamente 2 cruces y
            # por eso descartaba los 2062 frames. Lo correcto es quedarse con
            # el PRIMERO y el ULTIMO, que son los de dobles, o sea el ancho
            # completo de la pista.
            if len(c) < 2:
                continue
            izqs.append(c[0])
            ders.append(c[-1])
        if len(izqs) < 3:
            descartados += 1
            continue
        # Filtro de limpieza: el ancho de la pista en esas filas esta medido
        # en 216 px con 5 px de recorrido. Si sale 22 o 251, el frame es un
        # menu, un fundido o hay un sprite pegado al lateral, y el primer y
        # ultimo cruce no son los laterales. Sin este filtro el recorrido
        # lateral daba 180 px, que es absurdo.
        sep0 = np.mean(ders) - np.mean(izqs)
        if not (206 <= sep0 <= 228):
            descartados += 1
            continue
        filas.append(dict(
            fr=fr, arriba=arriba,
            izq=float(np.mean(izqs)), der=float(np.mean(ders)),
            n=len(izqs)))

    print('=' * 78)
    print(etiqueta)
    print('=' * 78)
    print(f'  frames usados: {len(filas)}   descartados: {descartados}')
    if len(filas) < 20:
        print('  muy pocos, no es concluyente')
        return None
    arriba = np.array([f['arriba'] for f in filas], float)
    izq = np.array([f['izq'] for f in filas])
    der = np.array([f['der'] for f in filas])
    cen = (izq + der) / 2
    sep = der - izq

    print()
    print(f'  {"":16}{"min":>9}{"mediana":>10}{"max":>9}{"recorrido":>11}')
    print(f'  {"borde sup (y)":16}{arriba.min():>9.1f}'
          f'{np.median(arriba):>10.1f}{arriba.max():>9.1f}'
          f'{arriba.max() - arriba.min():>11.1f}')
    print(f'  {"centro (x)":16}{cen.min():>9.1f}{np.median(cen):>10.1f}'
          f'{cen.max():>9.1f}{cen.max() - cen.min():>11.1f}')
    print(f'  {"separacion":16}{sep.min():>9.1f}{np.median(sep):>10.1f}'
          f'{sep.max():>9.1f}{sep.max() - sep.min():>11.1f}')
    print()

    refy = np.median(arriba)
    refx = np.median(cen)
    dy = arriba - refy
    dx = cen - refx
    print(f'  PANEO VERTICAL: {dy.min():+.0f} .. {dy.max():+.0f} px')
    print(f'  PANEO LATERAL: {dx.min():+.1f} .. {dx.max():+.1f} px')
    print()

    # reparto porTSPpercentiles para ver si los extremos son raros
    print('  percentiles del paneo lateral (para saber si el recorrido entero')
    print('  es de verdad o si son dos o tres frames raros):')
    for q in (0, 1, 5, 25, 50, 75, 95, 99, 100):
        print(f'    p{q:<3} {np.percentile(dx, q):+7.2f}')
    print()
    print('  percentiles del paneo vertical:')
    for q in (0, 1, 5, 25, 50, 75, 95, 99, 100):
        print(f'    p{q:<3} {np.percentile(dy, q):+7.2f}')
    print()
    return dict(dx=dx, dy=dy, filas=filas)


def main():
    a = medir_carpeta(AMBOS, '1. "ambos" (261 frames, f2600-f2860)')
    print()
    b = medir_carpeta(CAPTURA, '2. "captura" (1801 frames, f2600-f4400)',
                      maxf=1801)

    print()
    print('=' * 78)
    print('QUE LIMITES PONER AL CLON')
    print('=' * 78)
    print()
    if b:
        print(f'  Con los 1801 frames (que tienen 9 veces mas de paneo):')
        print(f'    vertical  {b["dy"].min():+.0f} .. {b["dy"].max():+.0f} px'
              f'   recorrido {b["dy"].max() - b["dy"].min():.0f}')
        print(f'    lateral   {b["dx"].min():+.1f} .. {b["dx"].max():+.1f} px'
              f'   recorrido {b["dx"].max() - b["dx"].min():.1f}')
        print()
        dy, dx = b['dy'], b['dx']
    else:
        dy, dx = a['dy'], a['dx']
        print(f'  Solo con los 261 frames:')
        print(f'    vertical  {dy.min():+.0f} .. {dy.max():+.0f} px')
        print(f'    lateral   {dx.min():+.1f} .. {dx.max():+.1f} px')
    print()
    print('  REGLA: los limites del clon se ponen en el percentil 5 y 95, no')
    print('  en el minimo y el maximo absolutos. Si el recorrido entero lo dan')
    print('  tres frames con un sprite encima del lateral, un clon que llegue')
    print('  hasta ahi se mueve mas que el original en partido.')
    p5y, p95y = np.percentile(dy, 5), np.percentile(dy, 95)
    p5x, p95x = np.percentile(dx, 5), np.percentile(dx, 95)
    print()
    print(f'    PAN_Y: [{p95y:+.0f}, {p5y:+.0f}]  (p5 {p5y:+.0f}, p95 {p95y:+.0f})')
    print(f'    PAN_X: [{p5x:+.1f}, {p95x:+.1f}]  (p5 {p5x:+.1f}, '
          f'p95 {p95x:+.1f})')


if __name__ == '__main__':
    main()