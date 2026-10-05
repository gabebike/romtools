"""
calib.py - Calibrar la camara del ORIGINAL: pixeles por metro.

Sin esto no se puede convertir el "2..15 px/frame" medido en la pantalla del
emulador a m/s, que es lo que necesita el clon.

La pista de tenis tiene medidas FIJAS, asi que si se localizan las lineas
blancas en la pantalla, el ancho de la pista en pixeles / 10.97 m da los
pixeles por metro de esa fila. Barriendo las filas se obtiene la escala en
funcion de la profundidad, que es exactamente lo que hace la proyeccion.

Salida: calibre_pista.csv  -> frame,y,xmin,xmax,px_por_m,ancho_m
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')
OUT = Path(r'K:\Documents\Proyecto predeterminado\romtools')

# ancho oficial entre los postesmos exteriores (dobles) y en simples
ANCHO_DOBLES_M = 10.970
ANCHO_SIMPLES_M = 8.230
LARGO_M = 23.770


def lineas(img):
    """Pixeles claros (lineas de pista, cordon, etc.)."""
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    mx = img.max(axis=2)
    mn = img.min(axis=2)
    # blancos/claros y poco saturados
    return (mx > 170) & ((mx - mn) < 70)


def ascii_mapa(img, paso=4):
    lum = img.mean(axis=2)
    chars = ' .:-=+*#%@'
    for y in range(0, img.shape[0], paso):
        fila = ''
        for x in range(0, img.shape[1], paso):
            v = lum[y, x]
            fila += chars[min(9, int(v / 25.6))]
        print(f'{y:3d} {fila}')


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    print(f'capturas: {len(frames)}  frames {frames[0]}..{frames[-1]}')

    # una captura a mitad de partido, con la pista completa visible
    objetivo = frames[len(frames) // 2]
    img = np.asarray(Image.open(DIR / f'f{objetivo}.png').convert('RGB'))
    print(f'imagen: f{objetivo}.png  {img.shape[1]}x{img.shape[0]}')

    print()
    print('=== mapa (cada caracter = 4x4 px, . oscuro -> @ claro) ===')
    ascii_mapa(img)

    msk = lineas(img)
    print()
    print('=== extension horizontal de los pixeles de linea, por fila ===')
    print('   y   xmin  xmax  ancho  px/m(si 10.97m)  ancho_m(si 10.97m)')
    filas = []
    for y in range(img.shape[0]):
        xs = np.where(msk[y])[0]
        if len(xs) < 12:
            continue
        xmin, xmax = int(xs.min()), int(xs.max())
        ancho = xmax - xmin + 1
        filas.append((y, xmin, xmax, ancho))
        if y % 4 == 0:
            print(f'{y:4d} {xmin:6d} {xmax:6d} {ancho:6d} '
                  f'{ancho / ANCHO_DOBLES_M:10.2f} '
                  f'{ancho * ANCHO_DOBLES_M / ancho:10.2f}')

    if not filas:
        print('no hay lineas: revisar el umbral')
        return

    ys = [f[0] for f in filas]
    print()
    print(f'filas con lineas: {ys[0]}..{ys[-1]} ({len(filas)} filas)')
    ancho_max = max(f[3] for f in filas)
    y_max = [f[0] for f in filas if f[3] == ancho_max]
    print(f'fila mas ancha: y={y_max}  ancho={ancho_max}px  '
          f'=> {ancho_max / ANCHO_DOBLES_M:.2f} px/m si la pista es de 10.97 m')
    ancho_min = min(f[3] for f in filas)
    y_min = [f[0] for f in filas if f[3] == ancho_min]
    print(f'fila mas estrecha: y={y_min[:6]}  ancho={ancho_min}px  '
          f'=> {ancho_min / ANCHO_DOBLES_M:.2f} px/m')

    with (OUT / 'calibre_pista.csv').open('w', encoding='utf-8') as fh:
        fh.write('y,xmin,xmax,ancho_px,px_por_m_dobles\n')
        for y, xmin, xmax, ancho in filas:
            fh.write(f'{y},{xmin},{xmax},{ancho},{ancho / ANCHO_DOBLES_M:.3f}\n')
    print(f'\nCSV en {OUT / "calibre_pista.csv"}')

    # ---- envision de las filas recortadas a la pista, en ASCII, para ver
    # ---- donde estan la linea de fondo, la red y las lineas de servicio
    print()
    print('=== recorte de la pista (x normalizado a 64 columnas) ===')
    print('    ' + ''.join(str(i % 10) for i in range(64)))
    for y in range(img.shape[0]):
        xs = np.where(msk[y])[0]
        if len(xs) < 12:
            continue
        xmin, xmax = int(xs.min()), int(xs.max())
        span = max(1, xmax - xmin)
        fila = ''
        for x in range(xmin, xmax + 1):
            fila += '#' if msk[y, x] else '.'
        # reducir a 64 columnas
        paso = max(1, len(fila) // 64)
        fila = fila[::paso][:64]
        if y % 3 == 0:
            print(f'{y:3d} {fila}')


if __name__ == '__main__':
    main()