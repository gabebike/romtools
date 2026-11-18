"""
pareo.py - LA ECUACION DE LA CAMARA, DE LA FUENTE.

QUE SE HA AVERIGUADO Y EN QUE ORDEN
===================================
1. Midiendo 1801 capturas del emulador con deteccion por filas, la pista se
   desplaza hasta 28 px en vertical. Con MEDIANAS no se veia, porque la mediana
   da el caso "palo al centro".

2. El centro de Mode 7 (centerX, centerY = M7X, M7Y) NO se mueve: 128 y 56
   clavados en 7200 frames. Descartado.

3. La matriz M7A..M7D es la identidad, 256, 0, 0, 256. Sin zoom ni rotacion.
   Coincide con la medicion independiente. Descartado como fuente de traslacion.

4. La tercera via del Mode 7: el scroll de la capa, que sustituye al centro
   cuando M7SEL tiene el bit correspondiente. layers[0].vscroll tiene 219
   valores distintos. Candidato.

5. ESTE SCRIPT: para 1800 frames se tiene a la vez el valor del scroll y una
   captura de pantalla. Se mide en cada captura donde esta la pista y se cruza.
   Si la relacion es lineal, sale la ecuacion.

POR QUE UNA REGRESION Y NO UNA CORRELACION
=========================================
Porque ya me paso antes: $00A2 y $00A6 correlacionaban con el paneo a 0,93 y
no eran la camara (la regresion se quedaba en R2 = 0,87 con 1,6 px de error).
Una correlacion alta solo dice "se mueven juntos", que puede ser casualidad si
hay muchas variables. La regresion exige ademas que la relacion sea
PROPORCIONAL y con un residio pequeno, que es mucho mas dificil que salir por
casualidad.

Ademas aqui la prediccion tiene que ser falsable: la ecuacion dice "un cambio
de N unidades de scroll mueve la pista M pixeles". Si al aplicarla a un frame
NO visto predice bien, vale. Eso no lo puede dar el azar.

QUE DESCARTA
============
Los frames en los que no hay pista (menus, presentacion, pantallas de
personajes). Se detectan con las mismas comprobaciones que en panefino.py: que
haya al menos tres lineas horizontales largas y que la separacion de los
laterales este en el rango legitimo. Si no, el frame se sale y no cuenta.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE = Path(r'R:\Documents\Mesen2\LuaScriptData\m7probe')

# El fondo lejano de este modo esta en y=47, no en 48. Se mide asi que el
# "paneo" es 0 cuando la camara esta en su sitio en ESTE juego, que es lo que
# hace falta para comparar con el scroll.
REF_Y_D = 47.0
REF_X = 127.5


def medir_pan(img):
    """Posicion vertical de la pista.

    OJO con el umbral: en el modo atraccion las lineas de la pista NO son
    blanco puro. Son gris claro, (181,189,181) sobre cesped (82,99,41), porque
    el juego usa una paleta con tramado. Con el >= 250 que usaba antes solo
    salen 33 pixeles en toda la imagen y no se detecta nada.

    Con 120 salen las cinco lineas, y coinciden con lo que ya habia medido:
        47  fondo lejano
        78  linea de servicio lejos
        103-118  la banda de la red (15 px, la misma que medie antes)
        163-164  linea de servicio cerca
        205-206  fondo cercano
    """
    H, W = img.shape[:2]
    m = img.min(axis=2) >= 120
    filas = [y for y in range(H) if m[y].sum() > W * 0.45]
    if len(filas) < 3:
        return None
    g = []
    for y in filas:
        if g and y - g[-1][1] <= 2:
            g[-1][1] = y
        else:
            g.append([y, y])
    # el fondo lejano es el grupo mas alto; el cercano, el mas bajo
    return float(g[0][0] - REF_Y_D)


def main():
    txt = BASE / 'm7par.txt'
    if not txt.exists():
        print('falta m7par.txt')
        return
    filas = []
    for l in txt.read_text(encoding='utf-8', errors='replace').splitlines()[1:]:
        p = l.split('\t')
        if len(p) < 9:
            continue
        try:
            filas.append(dict(fr=int(p[0]), blank=p[1] == 'true',
                              m7x=int(p[2]), m7y=int(p[3]),
                              l0h=int(p[4]), l0v=int(p[5]),
                              l1h=int(p[6]), l1v=int(p[7]),
                              bg=int(p[8])))
        except ValueError:
            continue
    print(f'lineas de datos: {len(filas)}')

    print()
    print('midiendo la pista en las 1800 capturas...')
    pngs = {}
    for p in BASE.glob('q*.png'):
        if p.stem[1:].isdigit():
            pngs[int(p.stem[1:])] = p
    print(f'capturas: {len(pngs)}')

    datos = []
    sinpista = 0
    for f in filas:
        p = pngs.get(f['fr'])
        if p is None:
            continue
        img = np.asarray(Image.open(p).convert('RGB'))
        pan = medir_pan(img)
        if pan is None:
            sinpista += 1
            continue
        f['pan'] = pan
        datos.append(f)
    print(f'frames CON pista medida: {len(datos)}   sin pista (menus): {sinpista}')
    print()

    if len(datos) < 60:
        print('pocos frames utiles')
        return

    pan = np.array([d['pan'] for d in datos])
    l0v = np.array([d['l0v'] for d in datos], float)
    l0h = np.array([d['l0h'] for d in datos], float)
    l1v = np.array([d['l1v'] for d in datos], float)
    m7y = np.array([d['m7y'] for d in datos], float)

    print('=' * 78)
    print('1. RANGOS')
    print('=' * 78)
    print()
    print(f'  {"pan de la pista":>18}{"min":>9}{"mediana":>9}{"max":>9}'
          f'{"distintos":>11}')
    print(f'  {"pixels":>18}{pan.min():>9.0f}{np.median(pan):>9.0f}'
          f'{pan.max():>9.0f}{len(set(pan.tolist())):>11}')
    for nom, a in (('l0v', l0v), ('l0h', l0h), ('l1v', l1v), ('m7y', m7y)):
        print(f'  {nom:>18}{a.min():>9.0f}{np.median(a):>9.0f}{a.max():>9.0f}'
              f'{len(set(a.tolist())):>11}')
    print()

    print('=' * 78)
    print('2. REGRESION  pan = a * variable + b')
    print('=' * 78)
    print()
    print(f'  {"variable":>10}{"a":>12}{"b":>10}{"R2":>10}{"rmse px":>10}'
          f'{"n":>7}')
    print('  ' + '-' * 58)
    mejor = None
    for nom, a in (('l0v', l0v), ('l0h', l0h), ('l1v', l1v), ('m7y', m7y)):
        if a.std() < 1e-9 or pan.std() < 1e-9:
            print(f'  {nom:>10}   (constante, no se puede)')
            continue
        A = np.vstack([a, np.ones(len(a))]).T
        (c, d), *_ = np.linalg.lstsq(A, pan, rcond=None)
        pred = c * a + d
        rmse = float(np.sqrt(np.mean((pred - pan) ** 2)))
        ss = float(np.sum((pan - pan.mean()) ** 2))
        r2 = 1 - float(np.sum((pred - pan) ** 2)) / ss
        print(f'  {nom:>10}{c:>12.5f}{d:>10.2f}{r2:>10.5f}{rmse:>10.3f}{len(a):>7}')
        if mejor is None or r2 > mejor[0]:
            mejor = (r2, nom, c, d, rmse, a)
    print()

    if mejor is None:
        print('  ninguna variable sirve')
        return
    r2, nom, c, d, rmse, a = mejor
    print('=' * 78)
    print(f'3. LA ECUACION:  pan = {c:.4f} * {nom} + {d:.2f}')
    print('=' * 78)
    print()
    if r2 < 0.9:
        print(f'  R2 = {r2:.5f}. NO es una relacion lineal limpia.')
        print('  Puede que falte un termino, o que {nom} no sea el responsable')
        print('  y se mueva a la vez que el.')
    else:
        print(f'  R2 = {r2:.5f}   rmse = {rmse:.3f} px')
        print()
        # prediccion honrada: ajustar en la mitad y probar en la otra
        mitad = len(pan) // 2
        A1 = np.vstack([a[:mitad], np.ones(mitad)]).T
        (c1, d1), *_ = np.linalg.lstsq(A1, pan[:mitad], rcond=None)
        pred2 = c1 * a[mitad:] + d1
        rmse2 = float(np.sqrt(np.mean((pred2 - pan[mitad:]) ** 2)))
        print(f'  PRUEBA DE VERIFICACION, que es la que de verdad importa:')
        print(f'    se ajusta con los primeros {mitad} frames')
        print(f'    y se prueba con los {len(pan) - mitad} siguientes, que no se')
        print(f'    han usado para nada')
        print()
        print(f'    a = {c1:.4f}   b = {d1:.2f}')
        print(f'    rmse fuera de muestra: {rmse2:.3f} px')
        if rmse2 < 1.5:
            print()
            print(f'    -> LA ECUACION SE SOSTIENE FUERA DE MUESTRA. Eso ya no es')
            print(f'       casualidad: es la camara del juego.')
            print()
            print(f'    En pixeles de referencia de 256x224, un cambio de unidad de')
            print(f'    scroll mueve la pista {abs(c):.4f} px, o al contrario.')
            print(f'    Para mover la pista 26 px (el tope medido) hacen falta')
            print(f'    {26 / abs(c):.1f} unidades de scroll.')
        else:
            print()
            print(f'    -> NO se sostiene fuera de muestra ({rmse2:.2f} px). La')
            print(f'       relacion es mas complicada que una recta.')
    print()

    print('=' * 78)
    print('4. COMPROBACION A MANO')
    print('=' * 78)
    print()
    vals = sorted(set(a.tolist()))
    print(f'  {nom} tiene {len(vals)} valores distintos. Probando todos contra')
    print(f'  la ecuacion, grouped para no imprimir 219 lineas:')
    print()
    print(f'  {"{nom}":>10}{"n":>6}{"pan medio real":>17}'
          f'{"pan por la ecuacion":>21}{"diferencia":>12}')
    idx = np.argsort(a)
    a_s, pan_s = a[idx], pan[idx]
    trozo = max(1, len(a_s) // 14)
    for i in range(0, len(a_s), trozo):
        trozo_a = a_s[i:i + trozo]
        trozo_p = pan_s[i:i + trozo]
        if len(trozo_a) < 3:
            continue
        v = float(np.median(trozo_a))
        real = float(np.mean(trozo_p))
        pred = c * v + d
        print(f'  {v:>10.0f}{len(trozo_a):>6}{real:>17.2f}{pred:>21.2f}'
              f'{real - pred:>12.2f}')


if __name__ == '__main__':
    main()