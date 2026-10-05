"""
comparar.py - EL CLON CONTRA EL ORIGINAL, PIXEL POR PIXEL.

LO QUE PIDE EL USUARIO
======================
"vuelve a mirar la cancha. el trapezoide esta mas marcado. y las lineas
horizontales de ambas canchas terminan antes los dibujos. necesito que lo copies
pixel por pixel"

Eso solo se puede hacer de una manera: poner las dos imagenes una encima de
otra y ver donde difieren. Midiendo por separado las dos se comparan numeros
sueltos; superponiendo se ve el fallo.

QUE SE DIBUJA
=============
Solo la pista, sin jugadores ni pelota, porque si no los sprites se mueven y
la comparacion no vale. La pista es lo que tiene que coincidir pixel por pixel,
y es justo lo que el usuario esta mirando.

LO QUE SE SALE
==============
1. La diferencia pixel a pixel, con un mapa de calor de donde esta el error.
2. Las cinco lineas medidas en cada una de las dos imagenes: fila y anchura.
   Eso responde directo a "el trapezoide esta mas marcado": si el clon pinta la
   linea de arriba mas ancha de lo que es, el trapezoide sale menos marcado.
3. Los extremos de cada linea: donde empieza y donde acaba. Que es lo de "las
   lineas horizontales terminan antes los dibujos".
4. Una IMAGEN con la original en un canal, el clon en otro, y la diferencia
   resaltada. Eso es el "copialo pixel por pixel" hecho visible.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
RAIZ = Path(__file__).resolve().parent.parent / 'smash-tennis-py'
sys.path.insert(0, str(RAIZ))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import pygame                                    # noqa: E402
from src.render import camera as Cam, sprites    # noqa: E402
from src.sim import court                        # noqa: E402
from src.sim.match import Partido                # noqa: E402

AQUI = Path(__file__).resolve().parent
ORIG = AQUI / 'orig400.png'
W, H = 256, 224


def render_clon(surface_key='hard'):
    pygame.init()
    pantalla = pygame.Surface((W, H))
    cam = Cam.Camera(W, H)
    cam.calc()
    p = Partido(n_humanos=0, dobles=False, court_key=surface_key, semilla=5)
    for _ in range(200):
        p.update(1 / 60)
    pantalla.fill((40, 70, 120))
    sprites.dibujar_pista(pantalla, cam, p.court_def['key'], p.surface.name,
                          p.ball.ball, True)
    cx = cam.cx
    sprites.dibujar_red(pantalla, cx, cam.y_red(), int(cam.ancho_red()),
                        cam.px_m_vertical(0.0) * court.NET_HEIGHT)
    arr = pygame.surfarray.array3d(pantalla).transpose(1, 0, 2).copy()
    pygame.quit()
    return arr


def lineas(img, umbral):
    mn = img.min(axis=2)
    m = mn >= umbral
    out = []
    for y in range(img.shape[0]):
        idx = np.nonzero(m[y])[0]
        if len(idx) == 0:
            continue
        ancho = idx.max() - idx.min() + 1
        if ancho < W * 0.5:
            continue
        out.append(dict(y=y, x1=int(idx.min()), x2=int(idx.max()),
                        ancho=int(ancho)))
    return out


def laterales(img, umbral, y0, y1):
    mn = img.min(axis=2)
    m = mn >= umbral
    out = []
    for y in range(y0, y1 + 1):
        idx = np.nonzero(m[y])[0]
        if len(idx) < 2:
            continue
        if idx.max() - idx.min() + 1 < W * 0.5:
            continue
        out.append((y, int(idx.min()), int(idx.max())))
    return out


def main():
    if not ORIG.exists():
        print('falta orig400.png')
        return
    orig = np.asarray(Image.open(ORIG).convert('RGB'))
    clon = render_clon()

    print('=' * 78)
    print('1. LAS LINEAS HORIZONTALES: ORIGINAL CONTRA CLON')
    print('=' * 78)
    print()
    # el umbral se busca mirando el histograma del original, no inventado
    mn = orig.min(axis=2)
    print('  el original tiene mucho azul de pista, asi que min(r,g,b) de las')
    print('  lineas no es 255. Se prueban varios umbrales y se elige el que')
    print('  da cinco lineas limpias en el original.')
    print()
    mejor = None
    for u in (120, 135, 150, 165, 180):
        lo = lineas(orig, u)
        lc = lineas(clon, u)
        print(f'  umbral {u:>3}:  original {len(lo):>3} lineas, clon {len(lc):>3}')
        if mejor is None and 3 <= len(lo) <= 7:
            mejor = u
    if mejor is None:
        mejor = 150
    print()
    print(f'  me quedo con el umbral {mejor}')
    print()
    lo = lineas(orig, mejor)
    lc = lineas(clon, mejor)
    print(f'  {"ORIGINAL":>28}')
    print(f'  {"y":>5}{"x1":>6}{"x2":>6}{"ancho":>8}')
    for d in lo:
        print(f'  {d["y"]:>5}{d["x1"]:>6}{d["x2"]:>6}{d["ancho"]:>8}')
    print()
    print(f'  {"CLON":>28}')
    print(f'  {"y":>5}{"x1":>6}{"x2":>6}{"ancho":>8}')
    for d in lc:
        print(f'  {d["y"]:>5}{d["x1"]:>6}{d["x2"]:>6}{d["ancho"]:>8}')
    print()

    print('=' * 78)
    print('2. EL TRAPECIODE')
    print('=' * 78)
    print()
    print('   Anchura de la pista en la fila mas alta y en la mas baja de cada')
    print('   uno. Si el clon tiene la de arriba mas ancha, el trapezoide sale')
    print('   menos marcado, que es lo que dice el usuario.')
    print()
    if lo and lc:
        print(f'  {"":10}{"arriba y":>9}{"arriba anc":>11}'
              f'{"abajo y":>9}{"abajo anc":>10}{"TRAPECIOIDE":>13}')
        for nom, ls in (('original', lo), ('clon', lc)):
            if not ls:
                continue
            a, b = ls[0], ls[-1]
            trap = b['ancho'] / a['ancho']
            print(f'  {nom:>10}{a["y"]:>9}{a["ancho"]:>11}'
                  f'{b["y"]:>9}{b["ancho"]:>10}{trap:>13.3f}')
        if len(lo) >= 2 and len(lc) >= 2:
            ta = lo[-1]['ancho'] / lo[0]['ancho']
            tc = lc[-1]['ancho'] / lc[0]['ancho']
            print()
            if tc < ta:
                print(f'  EL CLON TIENE EL TRAPECIODE MAS MARCADO ({tc:.3f} '
                      f'contra {ta:.3f}), no menos.')
                print('  O sea que la diferencia no esta en el trapecio sino en')
                print('  donde estan colocadas las lineas.')
            else:
                print(f'  EL CLON TIENE EL TRAPECIODE MENOS MARCADO ({tc:.3f} '
                      f'contra {ta:.3f}). Eso es justo lo que dice el usuario.')
    print()

    print('=' * 78)
    print('3. LOS LATERALES, PUNTO A PUNTO')
    print('=' * 78)
    print()
    y0 = max(lo[0]['y'] if lo else 100, 100)
    y1 = min(lo[-1]['y'] if lo else 210, 215)
    print(f'  de la fila {y0} a la {y1}')
    print()
    lo_l = dict((y, (a, b)) for y, a, b in laterales(orig, mejor, y0, y1))
    lc_l = dict((y, (a, b)) for y, a, b in laterales(clon, mejor, y0, y1))
    print(f'  {"y":>5}{"ORIG izq":>10}{"der":>6}{"anch":>7}'
          f'{"CLON izq":>10}{"der":>6}{"anch":>7}{"dif anch":>10}')
    for y in range(y0, y1 + 1, 4):
        if y not in lo_l or y not in lc_l:
            continue
        oa, ob = lo_l[y]
        ca, cb = lc_l[y]
        print(f'  {y:>5}{oa:>10}{ob:>6}{ob - oa:>7}'
              f'{ca:>10}{cb:>6}{cb - ca:>7}{(cb - ca) - (ob - oa):>10}')
    print()

    print('=' * 78)
    print('4. LOS EXTREMOS DE LAS LINEAS')
    print('=' * 78)
    print()
    print('   "las lineas horizontales terminan antes los drawings": hay que ver')
    print('   si el clon pinta la linea entera o la recorta.')
    print()
    print(f'  {"y":>5}  {"ORIGINAL":>34}   {"CLON":>34}')
    for y in range(0, H, 1):
        to = tramos_de(orig, y, mejor)
        tc = tramos_de(clon, y, mejor)
        if len(to) + len(tc) == 0:
            continue
        ancho_o = sum(b - a for a, b in to)
        ancho_c = sum(b - a for a, b in tc)
        if ancho_o < W * 0.5 and ancho_c < W * 0.5:
            continue
        print(f'  {y:>5}  {formatea(to):>34}   {formatea(tc):>34}')
        if y > 215:
            break
    print()

    # ------------------------------------------------------------ imagenes
    print('=' * 78)
    print('5. LAS IMAGENES')
    print('=' * 78)
    print()
    diff = np.abs(orig.astype(int) - clon.astype(int)).sum(axis=2)
    escala = np.clip(diff * 3, 0, 255).astype(np.uint8)

    # original en rojo, clon en verde, coincidencia en gris claro
    solape = np.zeros((H, W, 3), dtype=np.uint8)
    igual = diff < 30
    solape[..., 0] = orig[..., 0].astype(np.float64) * 0.4 + 255 * (~igual)
    solape[..., 1] = clon[..., 1].astype(np.float64) * 0.4 + 255 * (~igual)
    solape[..., 2] = orig[..., 2].astype(np.float64) * 0.4

    Image.fromarray(orig).resize((W * 3, H * 3), Image.NEAREST).save('c_orig.png')
    Image.fromarray(clon).resize((W * 3, H * 3), Image.NEAREST).save('c_clon.png')
    Image.fromarray(escala, mode='L').convert('RGB').resize(
        (W * 3, H * 3), Image.NEAREST).save('c_diff.png')
    Image.fromarray(solape).resize((W * 3, H * 3), Image.NEAREST).save('c_over.png')

    coincid = float(igual.mean()) * 100
    print(f'  pixeles que coinciden (dif < 30): {coincid:.1f}%')
    print(f'  pixeles que NO coinciden:         {100 - coincid:.1f}%')
    print()
    print('  c_orig.png   el original, x3')
    print('  c_clon.png   el clon, x3')
    print('  c_diff.png   donde difieren (negro = igual)')
    print('  c_over.png   el clon en VERDE sobre el original. Lo que se ve solo')
    print('               en rojo son pixeles que estan en el original y no en')
    print('               el clon, y al reves.')
    print()


def tramos_de(img, y, umbral):
    mn = img.min(axis=2)
    idx = np.nonzero(mn[y] >= umbral)[0]
    if len(idx) == 0:
        return []
    out = []
    ini = idx[0]
    prev = idx[0]
    for x in idx[1:]:
        if x - prev > 2:
            out.append((int(ini), int(prev) + 1))
            ini = x
        prev = x
    out.append((int(ini), int(prev) + 1))
    return [(a, b) for a, b in out if b - a >= 2]


def formatea(ts):
    if not ts:
        return ''
    return ' '.join(f'{a}-{b - 1}' for a, b in ts)


if __name__ == '__main__':
    main()