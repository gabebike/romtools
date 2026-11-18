"""
personajes.py - medidas de los personajes, y comprobacion de la proyeccion.

Lo que ya esta medido y es firme:
  * La camara NO se mueve: la pista ocupa y=50..208 (158 px) en las 1801
    capturas. Altura constante, minimo = maximo.
  * El centro de la pista esta en x=127-128, el centro de la pantalla. La
    camara mira de frente, sin desplazamiento lateral.
  * Laterales: x=31..223 (192 px) en el fondo lejano, x=16..238 (222 px) en
    el cercano. Estrechamiento 0.865.
  * Cinco lineas horizontales en y=50, 81, 105, 166, 208.

Lo que NO encaja: bajo una proyeccion de pinhole, las dos lineas de servicio
tienen que quedar simetricas respecto de la red. Medidas dan fracciones 0.196
y 0.734 respecto de la red, y eso exige distancias de mundo distintas a cada
lado. Con una real de 6.40 m a cada lado, el pinhole predice 0.138 y 0.640.

Este script mide la altura de los personajes en pixeles y su posicion en
pantalla. Como un personaje mide lo mismo en el mundo este donde este, su
altura en pixeles DICE su profundidad: si la proyeccion es correcta, la
altura en pixeles debe crecer con la misma ley que la escala del ancho.

De ahi sale, sin suponer nada:
  * la escala vertical en cada fila de la pantalla,
  * la altura de un personaje en metros, medida con la escala de su fila,
  * y si el centro de la pista se mantiene en x=128.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'R:\Documents\Mesen2\LuaScriptData\captura')

# Paleta real medida en las capturas del emulador. Son solo 106 colores, sin
# compresion, asi que el color exacto si sirve aqui (a diferencia del video).
VERDE_PISTA = [
    (90, 132, 115), (107, 156, 132), (156, 198, 181), (140, 181, 165),
    (66, 107, 90), (132, 173, 156), (115, 156, 140), (156, 206, 181),
    (173, 222, 198), (0, 156, 41), (0, 123, 24), (49, 173, 74),
    (49, 206, 90), (66, 189, 90), (66, 222, 107),
]
FONDO = [
    (173, 140, 115), (165, 115, 90), (165, 99, 66), (231, 165, 132),
    (231, 181, 156), (214, 165, 140), (214, 148, 115), (173, 156, 140),
    (222, 189, 165), (239, 206, 181), (222, 206, 189), (239, 222, 206),
]
AMARILLO = [(181, 181, 0), (132, 132, 0), (189, 173, 0), (239, 173, 99)]


def mascara(img, colores):
    m = np.zeros(img.shape[:2], dtype=bool)
    for c in colores:
        m |= np.all(img == np.array(c, dtype=np.uint8), axis=2)
    return m


def componentes(mask, minimo=14):
    """Componentes conexas de 8 vecinos, sin libreria de grafos."""
    H, W = mask.shape
    etiqueta = np.zeros((H, W), dtype=np.int32)
    actual = 0
    for sy in range(H):
        fila = mask[sy]
        for sx in range(W):
            if not fila[sx] or etiqueta[sy, sx]:
                continue
            actual += 1
            pila = [(sy, sx)]
            etiqueta[sy, sx] = actual
            n = 0
            minx = maxx = sx
            miny = maxy = sy
            while pila:
                y, x = pila.pop()
                n += 1
                if x < minx:
                    minx = x
                if x > maxx:
                    maxx = x
                if y < miny:
                    miny = y
                if y > maxy:
                    maxy = y
                for dy in (-1, 0, 1):
                    ny = y + dy
                    if ny < 0 or ny >= H:
                        continue
                    for dx in (-1, 0, 1):
                        nx = x + dx
                        if nx < 0 or nx >= W:
                            continue
                        if mask[ny, nx] and not etiqueta[ny, nx]:
                            etiqueta[ny, nx] = actual
                            pila.append((ny, nx))
            yield actual, n, minx, maxx, miny, maxy
            if n < minimo:
                etiqueta[etiqueta == actual] = 0


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    paso = max(1, len(frames) // 150)
    sel = frames[::paso][:150]
    print(f'capturas: {len(frames)}  muestreadas: {len(sel)}')

    medidas = []
    pelotas = []
    centros = []
    for fr in sel:
        img = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'))
        H, W = img.shape[:2]
        pista = mascara(img, VERDE_PISTA)
        fondo = mascara(img, FONDO)
        blanco = mascara(img, [(255, 255, 255), (214, 214, 214), (189, 189, 189)])
        amarillo = mascara(img, AMARILLO)

        # los laterales: columnas con blanco en la mitad baja de la pista
        mitad = slice(120, 200)
        cols = blanco[mitad].sum(axis=0)
        x_lat = [x for x in range(W) if cols[x] > 40]
        if len(x_lat) >= 3:
            izq = x_lat[0]
            der = x_lat[-1]
            centros.append((izq + der) / 2)

        # la pelota: manchas amarillas pequenas
        for _et, n, x0, x1, y0, y1 in componentes(amarillo, 3):
            pelotas.append(dict(fr=fr, n=n, x0=x0, x1=x1, y0=y0, y1=y1,
                                cx=(x0 + x1) / 2, cy=(y0 + y1) / 2))

        # los personajes: ni pista, ni blanco, ni fondo, dentro de la pantalla
        otros = ~pista & ~blanco & ~fondo & ~amarillo
        otros[:40, :] = False
        otros[215:, :] = False
        otros[:, :4] = False
        otros[:, -4:] = False
        for _et, n, x0, x1, y0, y1 in componentes(otros, 14):
            # quitar los que tocan el borde de la pantalla (no son personajes)
            medidas.append(dict(fr=fr, n=n, x0=x0, x1=x1, y0=y0, y1=y1,
                                ancho=x1 - x0 + 1, alto=y1 - y0 + 1,
                                pie=y1, cx=(x0 + x1) / 2))

    print()
    print('=== el centro de la pista ===')
    if centros:
        c = np.array(centros)
        print(f'  {len(c)} capturas  mediana {np.median(c):.1f}  '
              f'rango {c.min():.1f}-{c.max():.1f}')
        print(f'  el centro de la pantalla es 127.5')
        print('  si coincide, la camara no gira de lado')

    print()
    print('=== la pelota ===')
    if pelotas:
        tam = np.array([p['n'] for p in pelotas])
        alt = np.array([p['y1'] - p['y0'] + 1 for p in pelotas])
        anc = np.array([p['x1'] - p['x0'] + 1 for p in pelotas])
        print(f'  {len(pelotas)} detecciones')
        print(f'  pixeles por mancha: mediana {int(np.median(tam))}  '
              f'rango {tam.min()}-{tam.max()}')
        print(f'  alto: mediana {int(np.median(alt))} px  rango {alt.min()}-{alt.max()}')
        print(f'  ancho: mediana {int(np.median(anc))} px  rango {anc.min()}-{anc.max()}')
        print('  (la pelota crece con la profundidad, como todo lo demas)')

    print()
    print('=== los personajes: altura en pixeles segun la fila donde apoyan ===')
    if not medidas:
        print('  no se detectaron')
        return
    m = medidas
    # filtrar los que no parecen personajes verticales
    m = [d for d in m if 4 <= d['ancho'] <= 40 and 8 <= d['alto'] <= 90]
    m.sort(key=lambda d: d['pie'])
    print(f'  {len(m)} manchas con forma de personaje')
    print()
    print(f'{"pie y":>6}{"n":>5}{"ancho":>7}{"alto":>6}{"rel":>6}'
          f'{"px alto/m":>11}   histograma de la fila del pie')
    grupos = {}
    for d in m:
        grupos.setdefault(d['pie'], []).append(d)
    for pie in sorted(grupos):
        g = grupos[pie]
        alt = np.array([d['alto'] for d in g])
        anc = np.array([d['ancho'] for d in g])
        print(f'{pie:>6}{len(g):>5}{int(np.median(anc)):>7}'
              f'{int(np.median(alt)):>6}'
              f'{np.median(alt) / np.median(anc):>6.2f}'
              f'{np.median(alt) / 1.80:>11.1f}'
              f'   {"#" * min(60, len(g))}')

    print()
    print('=== la altura maxima medida por personaje ===')
    alt = np.array([d['alto'] for d in m])
    print(f'  mediana {int(np.median(alt))} px  max {alt.max()} px  '
          f'min {alt.min()} px')
    print()
    print('Un personaje mide en la realidad cerca de 1.75-1.85 m de alto.')
    print('Con la escala de su propia fila se puede convertir a metros.')
    print('Para eso hace falta la escala vertical de cada fila, que se saca')
    print('de los laterales: ancho_px / ancho_real.')

    print()
    print('=== escala por fila, con el ancho de la pista medido a mano ===')
    # Laterales medidos: x=31..223 arriba, x=16..238 abajo. Interpolar el
    # ancho de la pista en cada fila de forma lineal (la convergencia de las
    # lineas rectas de la pantalla es lineal en el espacio de la pantalla).
    x_izq_arriba, x_der_arriba = 31.0, 223.0
    x_izq_abajo, x_der_abajo = 16.0, 238.0
    y_arriba, y_abajo = 50.0, 208.0
    print(f'{"y":>5}{"ancho px":>10}{"px/m dobles":>13}{"px/m simple":>13}')
    for y in range(50, 209, 12):
        t = (y - y_arriba) / (y_abajo - y_arriba)
        anc = ((x_der_arriba - x_izq_arriba) * (1 - t)
               + (x_der_abajo - x_izq_abajo) * t)
        print(f'{y:>5}{anc:>10.1f}{anc / 10.97:>13.2f}{anc / 8.23:>13.2f}')


if __name__ == '__main__':
    main()
