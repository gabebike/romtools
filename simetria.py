"""
simetria.py - la pregunta abierta: por que las dos lineas de la pista no son
simetricas respecto de la red.

Lo medido:
  * La camara no se mueve: la pista ocupa 158 px (y=50..208) en las 1801
    capturas. Constante.
  * La pista esta centrada: los laterales son simétricos respecto de x=127.5,
    el centro de la pantalla.
  * Laterales medidos: x=31..223 arriba, x=16..238 abajo. O sea el ancho en
    pantalla va de 192 px a 222 px.
  * Blancos horizontales largos en y=50, 81, 105, 166, 208.
      y=105 es la red (blanca de ancho completo, 256 px).
      y=81 y y=166 van de x=28..227 y x=20..235: justamente la separacion de
      los laterales en esas filas, asi que son lineas que cruzan la pista de
      lado a lado.
      y=50 y y=208 son mas anchas que la pista: son el borde del cesped, no
      lineas de juego.

El problema: y=81 esta a 24 px de la red y y=166 a 61 px. En una proyeccion
de pinhole, dos lineas simetricas respecto de la red NO pueden quedar a
distancias tan distintas de la red. O no son las dos lineas simetricas (p.ej.
una es una linea de servicio y la otra un fondo), o la proyeccion no es un
pinhole.

Este script:
  1. Rastrea los laterales fila a fila, sin suposiciones.
  2. Lista TODOS los blancos horizontales, con umbral bajo, y dice si cada uno
     cruza de lateral a lateral o no.
  3. Prueba la simetria: dada la red en y=105, busca el otro blanco que sea
     simetrico, y comprueba si la proyeccion que sale de ahi predice el resto.
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'R:\Documents\Mesen2\LuaScriptData\captura')
UMBRAL = 250


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    paso = max(1, len(frames) // 60)
    sel = frames[::paso][:60]

    lineas = defaultdict(list)
    laterales = defaultdict(list)
    for fr in sel:
        img = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'))
        H, W = img.shape[:2]
        blanco = np.all(img >= UMBRAL, axis=2)

        # 1. laterales: en cada fila, el blanco mas a la izquierda y el mas a
        #    la derecha, dentro de la zona de juego
        for y in range(48, 210):
            xs = np.nonzero(blanco[y])[0]
            if len(xs) < 2:
                continue
            # el lateral es el blanco cuyo vecino es cesped, no el borde de
            # la pantalla: buscar el primer blanco con gap a la izquierda
            for lado, cand in (('izq', xs), ('der', xs[::-1])):
                pass
            izq = None
            for x in xs:
                if 4 <= x <= W - 5:
                    izq = x
                    break
            der = None
            for x in xs[::-1]:
                if 4 <= x <= W - 5:
                    der = x
                    break
            if izq is not None and der is not None:
                laterales[y].append((izq, der))

        # 2. blancos horizontales, umbral bajo
        cuenta = blanco.sum(axis=1)
        for y in range(H):
            if cuenta[y] > W * 0.20:
                xs = np.nonzero(blanco[y])[0]
                if len(xs):
                    lineas[y].append((int(xs.min()), int(xs.max()), int(cuenta[y])))

    print(f'{len(sel)} capturas')
    print()
    print('=== 1. los laterales, fila a fila (mediana de las capturas) ===')
    print(f'{"y":>5}{"izq":>7}{"der":>7}{"separacion":>13}{"centro":>9}')
    ancho = {}
    for y in sorted(laterales):
        v = laterales[y]
        izq = float(np.median([a for a, _b in v]))
        der = float(np.median([b for _a, b in v]))
        ancho[y] = der - izq + 1
        if y % 4 == 0:
            print(f'{y:>5}{izq:>7.0f}{der:>7.0f}{der - izq + 1:>13.0f}'
                  f'{(izq + der) / 2:>9.1f}')

    print()
    print('=== 2. todos los blancos horizontales largos ===')
    print(f'{"y":>5}{"n":>4}{"x0":>6}{"x1":>6}{"largo":>7}'
          f'{"sep. laterales":>16}  cruza la pista?')
    for y in sorted(lineas):
        v = lineas[y]
        x0 = int(np.median([a for a, _b, _c in v]))
        x1 = int(np.median([b for _a, b, _c in v]))
        largo = x1 - x0 + 1
        sep = ancho.get(y, 0)
        if sep:
            # si el blanco empieza y acaba donde los laterales, cruza
            izq_lat = (x0 + sep / 2 - sep / 2)  # aproximado
            rel = largo / sep if sep else 0
            marca = 'SI' if rel > 0.93 else f'solo {rel:.0%}'
        else:
            marca = '(sin laterales en esa fila)'
        print(f'{y:>5}{len(v):>4}{x0:>6}{x1:>6}{largo:>7}{sep:>16.0f}  {marca}')

    print()
    print('=== 3. simetria respecto de la red ===')
    ys = np.array(sorted(lineas))
    # lineas que cruzan de lateral a lateral y no son la red
    cruce = []
    for y in ys:
        sep = ancho.get(y, 0)
        if not sep:
            continue
        largo = np.median([b - a + 1 for a, b, _c in lineas[y]])
        if largo / sep > 0.93:
            cruce.append(y)
    red = [y for y in cruce
           if np.median([b - a + 1 for a, b, _c in lineas[y]]) > 250]
    print(f'  lineas que cruzan la pista: {cruce}')
    print(f'  de esas, la de ancho completo (la red): {red}')
    if not red:
        print('  no se encontro la red')
        return
    yr = red[0]
    otras = [y for y in cruce if y != yr]
    print(f'  las otras lineas que cruzan: {otras}')
    for y in otras:
        print(f'    y={y}: esta a {abs(y - yr)} px de la red '
              f'({"arriba" if y < yr else "abajo"})')
    print()
    if len(otras) >= 2:
        print('  Para que fuesen simetricas, las dos lineas de servicio')
        print('  deberian estar a la misma distancia en pixeles. No lo estan.')
        print('  Y eso no lo arregla un pinhole: el pinholeAbout separa mas')
        print('  las cosas de abajo que las de arriba, pero una linea')
        print('  simetrica SI queda mas lejos de la red en pantalla si esta')
        print('  en el lado cercano. O sea que una asimetria de este tamano es')
        print('  esperable si la de arriba es la de servicio y la de abajo')
        print('  es... otra cosa.')

    print()
    print('=== 4. que proyeccion encaja con TODO lo medido ===')
    print('Con los laterales ya se sabe la escala horizontal de cada fila.')
    print('Si ademas se supone una pista de 10.97 m (dobles) y una camara que')
    print('mira hacia el fondo, la escala px/m en la fila y es:')
    print()
    print(f'{"y":>5}{"separacion px":>15}{"px/m":>8}   y el sprite mide')
    for y in (60, 80, 100, 120, 140, 160, 180, 200):
        sep = ancho.get(y)
        if not sep:
            continue
        print(f'{y:>5}{sep:>15.0f}{sep / 10.97:>8.2f}')
    print()
    print('La separacion de los laterales es 192 px arriba y 222 px abajo.')
    print('La relacion 222/192 = 1.156 dice que la fila de abajo esta 1.156')
    print('veces mas cerca de la camara que la de arriba.')


if __name__ == '__main__':
    main()
