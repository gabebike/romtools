"""
comparar2.py - LA CANTA, MEDIDA IGUAL EN LOS DOS.

POR QUE EL PRIMER INTENTO FALLO
===============================
Comparar.py buscaba "filas con mucho blanco", pero en la pista los LATERALES
estan en todas las filas, asi que todas las filas cumplen y el resultado era la
anchura en cada fila, no las lineas horizontales. Son dos medidas distintas y
hacen falta dos detectores distintos:

    las lineas horizontales  ->  la tirada de blanco MAS LARGA de la fila.
                               En una fila normal son 2 pixeles (un lateral a
                               cada lado). En una linea son 150-250.
    los laterales           ->  el primer y el ultimo pixel de blanco de la
                               fila, que es la inclinacion de la pista.

Y por que importa: si el clon dibuja la linea de arriba mas ANCHA de lo que es,
el trapezoide sale menos marcado. Eso se ve comparando la anchura de las cinco
lineas, no promediando.

LO QUE SALE
===========
1. Las cinco lineas en los dos: fila, x inicial, x final, anchura.
2. Los tramos de cada linea. El usuario dice que "terminan antes los dibujos",
   asi que hay que ver si el clon pinta la linea entera o la recorta.
3. Los laterales fila a fila: la separacion es el trapezoide.
4. Imagenes: original en ROJO, clon en VERDE. Lo que solo se ve en un color es
   lo que no coincide.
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

import pygame                                       # noqa: E402
from src.render import camera as Cam, sprites       # noqa: E402
from src.sim import court                           # noqa: E402
from src.sim.match import Partido                   # noqa: E402

AQUI = Path(__file__).resolve().parent
ORIG = AQUI / 'orig400.png'
W, H = 256, 224
UMBRAL = 150
TIRADA_MIN = 120          # px: lo que tiene que medir un tramo para ser linea


def render_clon():
    """Pinta la pista del clon con la paleta de la pista del frame.

    El frame orig400.png es de una pista AZUL, que en el clon es la clave
    'night' (noche). Antes se pintaba con 'hard', que apunta a la pista verde, y
    por eso la comparacion pixel a pixel daba 0%: no solo la linea estaba mal,
    sino la pista entera.
    """
    pygame.init()
    pantalla = pygame.Surface((W, H))
    cam = Cam.Camera(W, H)
    cam.calc()
    p = Partido(n_humanos=0, dobles=False, court_key='night', semilla=5)
    for _ in range(200):
        p.update(1 / 60)
    surf = next(c for c in court.COURTS if c['key'] == 'night')
    from src.render.sprites import COLORES_DE
    pantalla.fill(COLORES_DE[surf['backdrop']]['out'])
    # OJO: dibujar_pista espera la CLAVE de pista, no el nombre del fondo. Antes
    # se le pasaba el fondo y por eso caia en COURTS[0] ('hard' -> 'dura'), que
    # es la pista VERDE, y la comparacion salia con los colores de otra pista.
    sprites.dibujar_pista(pantalla, cam, 'night', p.surface.name,
                          p.ball.ball, True)
    sprites.dibujar_red(pantalla, cam.cx, cam.y_red(), int(cam.ancho_red()),
                        cam.px_m_vertical(0.0) * court.NET_HEIGHT)
    arr = pygame.surfarray.array3d(pantalla).transpose(1, 0, 2).copy()
    pygame.quit()
    return arr


def tiradas(fila: np.ndarray):
    """Tramos de blanco de una fila, con su longitud."""
    idx = np.nonzero(fila)[0]
    if len(idx) == 0:
        return []
    out = []
    ini = prev = idx[0]
    for x in idx[1:]:
        if x - prev > 1:
            out.append((int(ini), int(prev) + 1))
            ini = x
        prev = x
    out.append((int(ini), int(prev) + 1))
    return out


def lineas_h(img):
    m = img.min(axis=2) >= UMBRAL
    res = []
    for y in range(img.shape[0]):
        ts = [t for t in tiradas(m[y]) if t[1] - t[0] >= TIRADA_MIN]
        if ts:
            res.append((y, ts))
    return res


def grupos(ys):
    """Agrupa filas contiguas en una sola linea (una linea ocupa varias filas)."""
    out = []
    for y, ts in ys:
        if out and y - out[-1][-1][0] <= 2:
            out[-1].append((y, ts))
        else:
            out.append([(y, ts)])
    return out


def main():
    if not ORIG.exists():
        print('falta orig400.png')
        return
    orig = np.asarray(Image.open(ORIG).convert('RGB'))
    clon = render_clon()

    print('=' * 78)
    print('1. LAS LINEAS HORIZONTALES')
    print('=' * 78)
    print()
    print(f'  Se busca la tirada de blanco de >= {TIRADA_MIN} px en cada fila, que')
    print('  es lo que distingue una linea horizontal de un lateral.')
    print()

    for nom, img in (('ORIGINAL', orig), ('CLON', clon)):
        gs = grupos(lineas_h(img))
        print(f'  --- {nom}: {len(gs)} lineas ---')
        print(f'  {"filas":>10}{"x1":>6}{"x2":>6}{"ancho":>7}{"n tramos":>10}')
        for g in gs:
            ys = [y for y, _ in g]
            ts = max((t for _, t in g), key=len)
            print(f'  {str(ys[0]) + "-" + str(ys[-1]):>10}'
                  f'{ts[0][0]:>6}{ts[-1][1] - 1:>6}'
                  f'{ts[-1][1] - ts[0][0]:>7}{len(ts):>10}')
        print()

    print('=' * 78)
    print('2. EL TRAPECIODE')
    print('=' * 78)
    print()
    print('   Anchura de la pista en la linea de arriba y en la de abajo.')
    print()
    go = grupos(lineas_h(orig))
    gc = grupos(lineas_h(clon))
    if go and gc:
        def extremos(gs):
            arr = []
            for g in gs:
                ts = max((t for _, t in g), key=len)
                arr.append((g[0][0], ts[0][0], ts[-1][1] - 1,
                            ts[-1][1] - ts[0][0]))
            return arr
        ao, ac = extremos(go), extremos(gc)
        print(f'  {"":10}{"linea":>6}{"y":>6}{"x1":>6}{"x2":>6}{"ancho":>8}')
        print('  ' + '-' * 42)
        for i in range(max(len(ao), len(ac))):
            if i < len(ao):
                print(f'  {"original":>10}{i + 1:>6}{ao[i][0]:>6}'
                      f'{ao[i][1]:>6}{ao[i][2]:>6}{ao[i][3]:>8}')
            if i < len(ac):
                print(f'  {"clon":>10}{i + 1:>6}{ac[i][0]:>6}'
                      f'{ac[i][1]:>6}{ac[i][2]:>6}{ac[i][3]:>8}')
            print()
        if len(ao) >= 2 and len(ac) >= 2:
            to = ao[-1][3] / ao[0][3]
            tc = ac[-1][3] / ac[0][3]
            print(f'  trapezoide original: {to:.3f}   (abajo/arriba)')
            print(f'  trapezoide del clon: {tc:.3f}')
            if tc < to - 0.02:
                print()
                print(f'  EL CLON TIENE EL TRAPECIODE MAS MARCADO. No es lo que')
                print(f'  dice el usuario, asi que el fallo esta en las POSICIONES,')
                print(f'  no en las proporciones.')
            else:
                print()
                print(f'  El clon tiene el trapezoide IGUAL o mas suave. Cuanto mas')
                print(f'  cerca de 1.0, menos marcado.')
    print()

    print('=' * 78)
    print('3. LOS LATERALES FILA A FILA (la separacion es el trapezoide)')
    print('=' * 78)
    print()
    mo = orig.min(axis=2) >= UMBRAL
    mc = clon.min(axis=2) >= UMBRAL
    print(f'  {"y":>5}{"ORIG izq":>10}{"der":>6}{"anch":>7}'
          f'{"CLON izq":>10}{"der":>6}{"anch":>7}{"dif":>7}')
    print('  ' + '-' * 63)
    for y in range(100, 215, 5):
        ao_ = np.nonzero(mo[y])[0]
        ac_ = np.nonzero(mc[y])[0]
        if len(ao_) < 2 or len(ac_) < 2:
            continue
        if ao_.max() - ao_.min() < 100 or ac_.max() - ac_.min() < 100:
            continue
        po, pc = int(ao_.max() - ao_.min()), int(ac_.max() - ac_.min())
        print(f'  {y:>5}{int(ao_.min()):>10}{int(ao_.max()):>6}{po:>7}'
              f'{int(ac_.min()):>10}{int(ac_.max()):>6}{pc:>7}{pc - po:>7}')
    print()

    # ------------------------------------------------------------- imagenes
    print('=' * 78)
    print('4. IMAGENES')
    print('=' * 78)
    print()
    diff = np.abs(orig.astype(int) - clon.astype(int)).sum(axis=2)
    igual = diff < 40

    # ROJO = solo original, VERDE = solo clon, GRIS = coincide
    vis = np.zeros((H, W, 3), dtype=np.uint8)
    gris = orig.astype(np.float64).mean(axis=2) * 0.35 + 40
    vis[..., 0] = np.where(igual, gris, 255)
    vis[..., 1] = np.where(igual, gris, 0)
    vis[..., 2] = np.where(igual, gris, 0)

    vis2 = np.zeros((H, W, 3), dtype=np.uint8)
    vis2[..., 0] = np.where(igual, gris, 0)
    vis2[..., 1] = np.where(igual, gris, 255)
    vis2[..., 2] = np.where(igual, gris, 0)

    ambos = (~igual) & (mo ^ mc)
    vis3 = np.zeros((H, W, 3), dtype=np.uint8)
    vis3[..., 0] = np.where(igual, gris, np.where(mc & ~mo, 0, 200))
    vis3[..., 1] = np.where(igual, gris, np.where(mo & ~mc, 0, 200))
    vis3[..., 2] = np.where(igual, gris, 0)

    for nom, a in (('c2_orig.png', orig), ('c2_clon.png', clon),
                   ('c2_solo_orig.png', vis), ('c2_solo_clon.png', vis2),
                   ('c2_over.png', vis3)):
        Image.fromarray(a.astype(np.uint8)).resize(
            (W * 3, H * 3), Image.NEAREST).save(AQUI / nom)

    print(f'  pixeles que coinciden: {igual.mean() * 100:.1f}%')
    print(f'  solo en el original:   {(mo & ~mc).sum():>7} px')
    print(f'  solo en el clon:       {(mc & ~mo).sum():>7} px')
    print(f'  en los dos:            {(mo & mc).sum():>7} px')
    print()
    print('  c2_solo_orig.png  ROJO donde el original tiene linea y el clon no')
    print('  c2_solo_clon.png  VERDE donde el clon tiene linea y el original no')
    print('  c2_over.png       ROJO/VERDE a la vez: los dos tienen linea pero')
    print('                    en sitios distintos')
    print()


if __name__ == '__main__':
    main()