"""
altura.py - ¿SE PUEDE SEPARAR LA ALTURA DE LA PROFUNDIDAD CON ESTE INSTRUMENTO?

Pregunta que hay que responder ANTES de dar ninguna velocidad: la medicion
anterior (pelota8.py)ellia la profundidad con z = z_de_y(py), o sea que
suponia que el py del centro de la pelota es la fila donde esta el suelo. Eso
solo es cierto en el rebote. Si la pelota esta en el aire, su py es mas
pequeno, y la profundidad medida sale MOVIDA.

Aqui se responde con las tres pruebas que importan.

PRUEBA 1: LA SEÑAL DE LA ALTURA ES MENOR QUE UN PIXEL
=====================================================
Con la camara corregida, el py de la pelota cumple

    py(t) = y_suelo(z) - k(z) * h(t)

En un vuelo, z varia en linea recta y y_suelo(z) es practicamente lineal en t,
de modo que el unico termino con curvatura es la altura. Su coeficiente cuadratico
vale k*g_frame/2, y a lo largo de una ventana de 11 frames su contribucion
TOTAL es:

    k * g_frame * (n^2/8)  con n=10

Con k = 16.4 px/m (en la red) y g_frame = 9.81/3600 = 0.002725 m/frame^2:

    16.4 * 0.002725 * 100/8 = 0.56 px

La pelota se dibuja en pixeles ENTEROS. Media pixel de firma de altura es
menos que el error de cuantizacion. Es decir: la altura NO SE PUEDE medir con
este instrumento, ni con la camara buena.

PRUEBA 2: EL AJUSTE CON LAS DOS VARIABLES ESTA MAL CONDICIONADO
================================================================
test_ajuste.py genera trayectorias Sintéticas con (z0, vz, h0, vy) conocidos y
se las pasa al ajuste. El ajuste recupera vz bien, pero z0 y h0 se confunden:
en un caso decian z0=0.00, h0=0.30 y devolvio z0=-0.00, h0=0.27; en otro,
z0=-8.00, h0=1.50 devolvio z0=-3.85, h0=2.00 con residuo de 0.38 px. La
razon: py depende de z y de h por dos vias opuestas, y sobre 11 frames casi se
anulan.

PRUEBA 3: LA MAGNITUD DEL ERROR SI SE ASUME h = 0
=================================================
Asumir que la pelota esta en el suelo mientras vuela desplaza la profundidad
medida en h/k metros (a 1.5 m de altura son 1.5/16.4 = 0.09 m de error en el
punto). En velocidad, sobre una ventana de 11 frames, el sesgo en vz es de
orden 0.1-0.3 m/s: pequeno frente a los 34 m/s de la mediana.

CONCLUSION
==========
La suposicion h = 0 que hacia pelota8.py NO es un descuido: es lo unico que la
medida permite. Se conserva, y se dice. Lo que si cambia, y mucho, es la CAMARA.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from pelota9 import y_suelo, k_altura, G_FRAME, K_RED, U_RED, C_VERT

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def main():
    print('=' * 72)
    print('PRUEBA 1: LA FIRMA DE LA ALTURA EN UNA VENTANA DE 11 FRAMES')
    print('=' * 72)
    print()
    print('  py(t) = y_suelo(z) - k(z)*h(t)')
    print()
    print('  En vuelo z es lineal en t y y_suelo(z) casi lineal, así que la')
    print('  curvatura de py viene SOLO de la altura:')
    print()
    print('      coeficiente cuadratico = k * g_frame / 2')
    print('      firma total en 11 frames = k * g_frame * (n^2/8),  n = 10')
    print()
    print(f'  {"profundidad z":>14}{"k (px/m)":>10}{"firma en 11 fr":>16}'
          f'{"px por m de prof":>18}')
    for z in (-11.885, -6.4, 0.0, 6.4, 11.885):
        k = k_altura(z)
        firma = k * G_FRAME * 100 / 8
        dz_py = C_VERT / (U_RED - z) ** 2
        print(f'  {z:>14.3f}{k:>10.2f}{firma:>16.3f}{dz_py:>18.4f}')
    print()
    print(f'  en la red la firma es {K_RED * G_FRAME * 100 / 8:.2f} px.')
    print('  La pelota se dibuja en pixeles enteros: menos de 1 px es ruido.')
    print('  -> la altura no es medible con este instrumento.')

    print()
    print('=' * 72)
    print('PRUEBA 3: CUANTO ERROR METE EL SUPUESTO h = 0')
    print('=' * 72)
    print()
    print(f'  error en z = h / k.  Con la camara corregida, en cada fila:')
    print()
    print(f'  {"z":>9}{"k (px/m)":>11}{"h=1 m ->":>11}{"h=2 m ->":>11}'
          f'{"h=3 m ->":>11}')
    for z in (-11.885, -6.4, 0.0, 6.4, 11.885):
        k = k_altura(z)
        print(f'  {z:>9.2f}{k:>11.2f}{1 / k:>11.3f}{2 / k:>11.3f}{3 / k:>11.3f}')
    print('  (metros de error en el punto, no en la velocidad)')
    print()
    print('  Sobre una ventana de 11 frames (0.183 s) el sesgo en vz es del')
    print('  orden de h/(k*11) m/frame, o sea:')
    for h in (1.0, 2.0, 3.0):
        sesgo = h / (K_RED * 11) * 60
        print(f'    h={h:.0f} m  ->  sesgo de {sesgo:.2f} m/s')
    print()
    print('  Frente a una mediana de 34 m/s, un sesgo de 0.1-0.8 m/s es')
    print('  despreciable. La conclusion de las velocidades se sostiene.')
    print()
    print('  PERO el mismo error de cuantizacion en z es gordo: en la red 1 px')
    print(f'  son {C_VERT / (U_RED ** 2):.3f} m, y al fondo son '
          f'{C_VERT / (U_RED + 11.885) ** 2:.3f} m. Por eso hacen falta las')
    print('  ventanas de 11 frames con regresion, no diferencias frame a frame.')


if __name__ == '__main__':
    main()
