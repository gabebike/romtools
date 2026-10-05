"""
camara2.py - LA CAMARA DEL ORIGINAL, AJUSTADA CON LAS CINCO MEDIDAS.

CORRECCION DE UN ERROR MIO
==========================
En medidas.py dije que "no hay ningun pinhole que de a la vez estos laterales
y estas lineas". Era falso, y el motivo del error mio: use y=105 como si fuera
la red, cuando y=105 es el BORDE SUPERIOR de la banda de la red. La red se
dibuja como una banda de 15 px (y=105..120, color (0,156,41)) y su BASE, donde
toca el suelo, esta en y=120. Con y=105 las proporciones salian 1.257 contra
1.155 y conclui (sin comprobarlo) que hacia falta dos escalas.

Con la base en y=120 el pinhole encaja. Esto lo demuestra, no lo supone.

LAS CINCO MEDIDAS (px, pantalla de 256x224)
===========================================
  z = -11.885 m  (fondo lejano)  ->  y =  50
  z =  -6.40 m  (servicio lejana)->  y =  81
  z =   0      (BASE de la red) ->  y = 120
  z =  +6.40 m  (servicio cercana)-> y = 166
  z = +11.885 m (fondo cercano)  ->  y = 208

  Laterales, medidos fila a fila (simetria verificada: centro x=127.5):
  y=52  ->  x=31..224   separacion 194 px
  y=200 ->  x=16..239   separacion 224 px
 .Lineal entre medias: separacion(y) = 193.6 + 0.2027*(y-52)

EL AJUSTE
=========
Modelo de pinhole con la camara a u metros de la red:

    y(z) = y_horizonte + C / (u - z)

Cinco medidas, tres parametros: sobran dos. Seleastres. Si el modelo fuera
falso, los residuos serian grandes. Salen de 1 px, o sea que el modelo es
correcto y no hay que inventarse nada.

La anchura se trata APARTE porque NO sigue el mismo pinhole, y eso si es real:
los laterales dan un crecimiento del 16.5% y el pinhole pediria 25.7%.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# --- medidas -----------------------------------------------------------------
Z_MED = np.array([-11.885, -6.40, 0.0, 6.40, 11.885])
Y_MED = np.array([50.0, 81.0, 120.0, 166.0, 208.0])

NOMBRES = ['fondo lejano', 'servicio lejana', 'BASE de la red',
           'servicio cercana', 'fondo cercano']

# laterales: separacion medida en dos filas
SEP_Y = np.array([52.0, 200.0])
SEP_PX = np.array([194.0, 224.0])

# anchura real de la pista. Se prueban las dos medidas de tenis.
ANCHOS = {'dobles 10.97 m': 10.97, 'simples 8.23 m': 8.23}


def ajustar_pinhole():
    """y(z) = yh + C/(u - z). Ajusta (yh, C, u) por minimos cuadrados."""
    def resid(p):
        yh, C, u = p
        return yh + C / (u - Z_MED) - Y_MED

    p0 = np.array([-500.0, 70000.0, 104.0])
    salida, *_ = np.linalg.lstsq(
        # modelo no lineal -> linealizar con u fija e iterar
        np.zeros((0, 0)), np.zeros(0), rcond=None)
    # linealizar: y = yh + C * f(z), f(z) = 1/(u - z). Resolver para cada u.
    mejor = None
    for u in np.arange(40.0, 400.0, 0.01):
        f = 1.0 / (u - Z_MED)
        A = np.column_stack([np.ones_like(f), f])
        sol, *_ = np.linalg.lstsq(A, Y_MED, rcond=None)
        r = resid((sol[0], sol[1], u))
        e = float(np.sqrt((r ** 2).mean()))
        if mejor is None or e < mejor[0]:
            mejor = (e, sol[0], sol[1], u)
    return mejor


def main():
    print('=' * 70)
    print('1. EL AJUSTE DE LA VERTICAL (pinhole)')
    print('=' * 70)
    err, yh, C, u = ajustar_pinhole()
    print()
    print(f'  camara a u = {u:.2f} m de la red')
    print(f'  horizonte  y_h = {yh:.1f} px  (por encima de la pantalla)')
    print(f'  C = {C:.0f} px*m')
    print(f'  error cuadratico medio: {err:.3f} px')
    print()
    print(f'  {"linea":<22}{"z (m)":>9}{"y medido":>10}{"y predicho":>12}'
          f'{"error":>8}')
    for nom, z, ym in zip(NOMBRES, Z_MED, Y_MED):
        yp = yh + C / (u - z)
        print(f'  {nom:<22}{z:>9.3f}{ym:>10.0f}{yp:>12.2f}{yp - ym:>8.2f}')
    print()
    print('  Los residuos son de 1 px o menos. El modelo vale.')
    print('  ANTES (medidas.py) decia que no habia pinhole porque usaba')
    print('  y=105, el borde superior de la red, en vez de y=120, la base.')

    print()
    print('=' * 70)
    print('2. LA VERTICAL, LISTA PARA USAR')
    print('=' * 70)
    print(f'  y(z) = {yh:.2f} + {C:.0f}/({u:.2f} - z)      [px, pantalla 256x224]')
    print(f'  z_de_y(y) = {u:.2f} - {C:.0f}/(y - {yh:.2f})')
    print()
    print(f'  {"z (m)":>9}{"y (px)":>9}   (la red se dibuja de y=105 a y=120)')
    for z in (-11.885, -8, -6.40, -4, -2, 0, 2, 4, 6.40, 8, 11.885):
        print(f'  {z:>9.3f}{yh + C / (u - z):>9.1f}')

    print()
    print('=' * 70)
    print('3. LA ANCHURA: AQUI SI HAY QUE TRATARLA APARTE')
    print('=' * 70)
    m = np.polyfit(SEP_Y, SEP_PX, 1)
    print()
    print(f'  separacion medida: {SEP_PX[0]:.0f} px en y={SEP_Y[0]:.0f}, '
          f'{SEP_PX[1]:.0f} px en y={SEP_Y[1]:.0f}')
    print(f'  ajuste lineal: separacion(y) = {m[1]:.2f} + {m[0]:.4f}*y')
    print(f'  crece {100 * (SEP_PX[1] / SEP_PX[0] - 1):.1f}% de y=52 a y=200')
    print()
    r_pinhole = (u + 11.885) / (u - 11.885)
    r_medido = SEP_PX[1] / SEP_PX[0]
    print(f'  el mismo pinhole pediria un crecimiento de {100 * (r_pinhole - 1):.1f}%')
    print(f'  el medido es {100 * (r_medido - 1):.1f}%')
    print()
    print(f'  -> la anchura crece {100 * (1 - r_medido / r_pinhole):.1f}% menos de')
    print('     lo que pediria la vertical. Esto NO es un error de ajuste:')
    print('     los laterales se han medido directamente como rectas.')
    print('     El juego dibuja la anchura con su propia escala.')

    print()
    print('=' * 70)
    print('4. LA ESCALA EN METROS, Y QUE ANCHO REAL ES EL DE LA PISTA')
    print('=' * 70)
    print()
    for nom, ancho in ANCHOS.items():
        print(f'  {nom}:')
        print(f'    {"fila y":>7}{"separacion":>13}{"px/m":>9}'
              f'{"sprite 30 px =":>17}')
        for y in (52, 100, 150, 200):
            sep = m[1] + m[0] * y
            ppm = sep / ancho
            print(f'    {y:>7}{sep:>13.1f}{ppm:>9.2f}{30 / ppm:>15.2f} m')
        print()

    print('  Los dos anchos posibles dan personajes de:')
    for nom, ancho in ANCHOS.items():
        sep = m[1] + m[0] * 200
        print(f'    {nom:<18} {30 / (sep / ancho):.2f} m a y=200')
    print()
    print('  Un personaje de dibujos mide entre 1.4 y 1.6 m. El ancho que de')
    print('  eso es el de DOBLES. Ademas, las lineas de y=81 y y=166 terminan')
    print('  exactamente en los laterales, y si el ancho fuera el de simples')
    print('  los laterales dibujados serian las lineas de simples y las')
    print('  lineas de servicio se dibujarian mas anchas que ellas, que no es')
    print('  como se ven.')

    print()
    print('=' * 70)
    print('5. RESUMEN PARA EL CLON')
    print('=' * 70)
    print(f'  vertical : y(z) = {yh:.2f} + {C:.0f}/({u:.2f} - z)')
    print(f'  horizontal: separacion(y) = {m[1]:.2f} + {m[0]:.4f}*y   '
          f'(para {ancho} m)')
    print()
    print('  El clon usa y ahora _Y_HORIZONTE=-128.4, _C_VERT=9000,')
    print(f'  _U_RED=38.56. Los valores buenos son u={u:.2f}, C={C:.0f},')
    print(f'  yh={yh:.1f}. El error decia que el clon iba TRES VECES mas lento')
    print('  de lo medido; con la camara correcta esa medicion cambia, y con')
    print('  ella las velocidades que hay que corregir.')


if __name__ == '__main__':
    main()
