"""
generar_figuras.py - LAS DOS FIGURAS DE LOS BORDES, MEDIDAS Y GUARDADAS.

Son las dos personas que se ven pegadas a los laterales de la pista en
orig400.png: una a la izquierda, entre x0 y x6, y otra a la derecha, entre
x251 y x255. En el clon no estaban, y valian 191 pixeles de error, que es el
tercer cajon de error de toda la pantalla.

POR QUE UNA FIGURA MEDIDA Y NO UN SPRITE DEL ROM
------------------------------------------------
Si, hay sprites: extraer_sprites.py ya saco `borde_izq.png` y `borde_der.png`
de los objetos 64-66 y 56-60 de la OAM, y estan validados. Pero salen del
volcado de pantalla6_f1.png, que es la pista MORADA, y aqui el cotejo se hace
contra orig400.png, que es la AZUL. Puestos los dos PNG encima de orig400.png
y buscando la mejor colocacion:

    borde_izq  x0  y96   ->  35/147 pixeles exactos  ( 24 %)
    borde_der  x251 y69  ->  77/86  pixeles exactos  ( 90 %)

O sea que la de la derecha se parece bastante y la de la izquierda no se
parece nada: NO SON LA MISMA GENTE. Las dos pistas tienen gente distinta en
los bordes. Mezclarlas seria mezclar sesiones, que es lo que no se hace.

Ademas la OAM de orig400.png no esta volcada, asi que no hay manera de
recomponerlas desde el ROM: hay que medirlas.

COMO SE SEPARRAN DEL FONDO
---------------------------
No hace falta suponer nada: en las dos cajas el FONDO del clon ya coincide
pixel a pixel con el del original (el cesped de lejos (49,82,123), su tramado
(66,82,99) y el de cerca (57,90,132)). Asi que todo lo que difiere ES la
figura, y lo que no difiere es fondo y se queda transparente. El script lo
comprueba antes de escribir nada: si alguna caja tuviera fondo que no coincide,
lo diria y no se fiaria.

DONDE SE PEGAN (y por que se van con la camara)
-----------------------------------------------
Las cajas se anclan a la geometria de la red, igual que el resto de la escena:

    izq   x = red_x0 - 9    y = red_y - 9     (caja 7x27,  x0..x6,  y94..y120)
    der   x = red_x1 + 7    y = red_y - 35    (caja 5x53,  x251..x255, y68..y120)

con red_x0 = 9 y red_x1 = 244 y red_y = 103 a paneo 0. Se desplazan con el
paneo en los DOS ejes, que es lo que hace cualquier cosa del mundo: la mascara
del tramado ya se desplaza asi (ver generar_tramado.py), y una persona pegada
a la linea de fondo no puede quedarse clavada mientras la pista se mueve.

LA GUARDA QUE FALTABA (y por que existe)
----------------------------------------
El alpha sale de comparar orig400 con LA CAPTURA DEL CLON, y eso es peligroso:
si se vuelve a ejecutar cuando la captura YA TIENE las figuras, las dos
imagenes son iguales dentro de la caja, `dif` sale todo False y el script se
escribe a si mismo un PNG completamente transparente. Eso paso el 07/10: las
figuras desaparecieron del clon y nadie lo vio, porque la textura ya importada
(.godot/imported) seguia siendo la buena y solo al reimportar el 09/10 con
`--import` para exportar el .exe salio el alpha a cero y con el las figuras.

Asi que ahora:

    * si `dif` sale vacio, NO SE ESCRIBE NADA y el programa sale con 1;
    * se puede pasar la captura de referencia como argumento, para no depender
      de que salida/captura_godot_256.png este en un estado concreto;
    * antes de escribir se comprueba que el alpha tiene opacos, y despues de
      escribir se rele el fichero y se vuelve a comprobar.

Uso:
    python generar_figuras.py                        (captura por defecto)
    python generar_figuras.py salida/otra_256.png    (captura SIN figuras)
    python generar_figuras.py --check-only           (solo mira lo ya escrito)

`--check-only` NO necesita captura: rele los dos PNG que estan en disco y
compara su RGB contra orig400 dentro de la caja, caja a caja. Tiene que dar
0 pixeles distintos y al menos un pixel opaco; si no, sale con 1. Es la
comprobacion rapida de que nadie ha vuelto a escribir los PNG a vacio, y no
depende de en que estado este salida/captura_godot_256.png (que es justo lo
que fallo el 07/10).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = Path(__file__).resolve().parent
ORIG = AQUI / 'orig400.png'
CLON = AQUI / 'salida' / 'captura_godot_256.png'
GODOT = Path(r'R:\Documents\Proyecto predeterminado\smash-tennis-godot'
             r'\assets\sprites')

# nombre, x0, x1, y0, y1  (inclusivos), y el ancla respecto a la red
CAJAS = (
    ('figura_izq', 0, 6, 94, 120, -9, -9),
    ('figura_der', 251, 255, 68, 120, 7, -35),
)

# lo que hay de fondo en esas cajas, medido en las dos imagenes
FONDO = ((49, 82, 123), (66, 82, 99), (57, 90, 132))

# PIXELES DE FONDO DECLARADOS DENTRO DE LA MASCARA, MEDIDOS Y NO TOCADOS.
#
# `cocido` cuenta pixels cuyo color en el original es de FONDO pero que difieren
# del clon: si hay muchos, la mascara se esta comiendo pista. En la caja DER
# hay EXACTAMENTE 2, y estan medidos: x=253 en las filas 70 y 71. Ahi la linea
# del lateral derecho del original se interrumpe justo a la izquierda de la
# gorra azul (24,57,115) de la figura, y el pixel queda con el color de la
# pista; el clon SIN figura ponia linea ahi. Puestos los tres fotogramas uno
# al lado del otro (romtools/salida/zoom_gorra.png), el original y el clon CON
# la figura son identicos y solo el clon sin figura se sale.
#
# Es la misma idea que las 11 celdas sin dato de sprites_puerta.py: si un dia
# sube de 2, algo se ha movido y hay que volver a mirarlo, no tragarselo.
COCIDO_DECLARADO = {'figura_izq': 0, 'figura_der': 2}


def comprobar_pngs() -> int:
    """--check-only: lo que hay en disco contra orig400, sin captura.

    Un PNG escrito a vacio (el fallo del 07/10) tiene 0 opacos y aqui se cae;
    un PNG escrito desde otra captura tiene RGB que no es el de orig400 y
    tambien se cae.
    """
    print(f'comprobando los PNG de {GODOT} contra {ORIG.name}')
    if not ORIG.is_file():
        print(f'no existe {ORIG}')
        return 1
    o = np.asarray(Image.open(ORIG).convert('RGB')).astype(int)
    malos = 0
    for nom, x0, x1, y0, y1, ax, ay in CAJAS:
        salida = GODOT / f'{nom}.png'
        if not salida.is_file():
            print(f'{nom}: NO EXISTE {salida}')
            malos += 1
            continue
        img = np.asarray(Image.open(salida))
        alto, ancho = y1 - y0 + 1, x1 - x0 + 1
        if img.shape[:2] != (alto, ancho):
            print(f'{nom}: mide {img.shape[1]}x{img.shape[0]} y la caja '
                  f'es {ancho}x{alto}')
            malos += 1
            continue
        opacos = int((img[:, :, 3] > 0).sum())
        # el RGB se copia de orig400 ENTERO, opaco o no, asi que TODOS los
        # pixeles tienen que coincidir: cualquier RGB distinto es un PNG
        # escrito desde otra cosa
        box_o = o[y0:y1 + 1, x0:x1 + 1]
        distintos = int((img[:, :, :3] != box_o).any(axis=2).sum())
        print(f'{nom}: caja {ancho}x{alto}   pixeles opacos: {opacos}   '
              f'RGB distinto de {ORIG.name}: {distintos}')
        if opacos == 0:
            print('    ERROR: el PNG esta vacio; alguien lo ha escrito a cero')
            malos += 1
        if distintos:
            print('    ERROR: el RGB no es el de orig400 en esa caja')
            malos += 1
    if malos:
        print(f'\nFALLO: {malos} figura(s) no estan como se midieron')
        return 1
    print('\nLas dos figuras siguen como se midieron: 0 pixeles distintos.')
    return 0


def main() -> int:
    # los flags no son rutas: si no se separan, --check-only se toma por una
    # captura y el programa dice "no existe la captura --check-only"
    flags = [a for a in sys.argv[1:] if a.startswith('--')]
    rutas = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--check-only' in flags:
        return comprobar_pngs()
    desconocidos = [f for f in flags if f != '--check-only']
    if desconocidos:
        print(f'flags que no reconozco: {" ".join(desconocidos)}')
        print(__doc__)
        return 2

    clon = Path(rutas[0]) if rutas else CLON
    if not clon.is_file():
        print(f'no existe la captura {clon}')
        return 1
    o = np.asarray(Image.open(ORIG).convert('RGB')).astype(int)
    g = np.asarray(Image.open(clon).convert('RGB')).astype(int)
    GODOT.mkdir(parents=True, exist_ok=True)
    print(f'orig400.png contra {clon}')
    malos = 0

    for nom, x0, x1, y0, y1, ax, ay in CAJAS:
        box_o = o[y0:y1 + 1, x0:x1 + 1]
        box_g = g[y0:y1 + 1, x0:x1 + 1]
        dif = (box_o != box_g).any(axis=2)

        # LA GUARDA: ver la cabecera. Sin figuras que comparar no hay mascara,
        # y un PNG con alpha a cero es un PNG que no se ve.
        if not dif.any():
            salida = GODOT / f'{nom}.png'
            previo = 0
            if salida.is_file():
                previo = int((np.asarray(Image.open(salida))[:, :, 3] > 0).sum())
            if previo > 0:
                print(f'{nom}: LA CAPTURA YA TIENE LA FIGURA, y el PNG escrito '
                      f'tiene {previo} pixeles opacos: NADA QUE HACER')
                continue
            print(f'{nom}: LA CAPTURA YA TIENE LA FIGURA y el PNG de antes '
                  f'esta vacio: NO SE PUEDE REGENERAR CON ESTA CAPTURA')
            print('    Pasa una captura SIN las figuras, hecha con '
                  '--sinpaneo --sinhud.')
            malos += 1
            continue

        # comprobacion 1: que no quede NADA de la figura fuera de la caja.
        # Un halo de 1 px alrededor tiene que estar limpio, si no, la caja
        # se queda corta y se cortaria un brazo.
        halo = 0
        for yy in range(max(0, y0 - 1), min(224, y1 + 2)):
            for xx in range(max(0, x0 - 1), min(256, x1 + 2)):
                if x0 <= xx <= x1 and y0 <= yy <= y1:
                    continue
                if (o[yy, xx] != g[yy, xx]).any():
                    halo += 1

        # comprobacion 2: dentro de la mascara, cuantos pixeles son de FONDO.
        # Si son muchos, la mascara se esta comiendo fondo y habria que
        # estrecharla; si es 0, todo lo opaco es figura de verdad.
        cocido = 0
        for i in range(box_o.shape[0]):
            for j in range(box_o.shape[1]):
                if dif[i, j] and tuple(int(v) for v in box_o[i, j]) in FONDO:
                    cocido += 1

        declarado = COCIDO_DECLARADO.get(nom, 0)
        print(f'{nom}: caja x{x0}-{x1} y{y0}-{y1} '
              f'({x1 - x0 + 1}x{y1 - y0 + 1})')
        print(f'    pixeles que difieren: {int(dif.sum())}   '
              f'halo con diferencia (tiene que ser 0): {halo}')
        print(f'    de la mascara, pixeles que son de FONDO: {cocido}   '
              f'(declarados: {declarado})')

        if halo:
            print('    OJO: hay figura FUERA de la caja; agrandarla')
            malos += 1
            continue

        if cocido > declarado:
            print(f'    OJO: {cocido} pixeles de fondo en la mascara y solo '
                  f'habia {declarado} declarados; la mascara se esta comiendo '
                  f'pista')
            malos += 1
            continue

        # comprobacion 3: que colores lleva la figura
        colores = sorted({tuple(int(v) for v in box_o[i, j])
                          for i in range(box_o.shape[0])
                          for j in range(box_o.shape[1]) if dif[i, j]})
        print(f'    colores de la figura: {len(colores)}  '
              f'{colores if len(colores) <= 12 else colores[:12] + ["..."]}')

        rgba = np.zeros((y1 - y0 + 1, x1 - x0 + 1, 4), dtype=np.uint8)
        rgba[:, :, :3] = box_o
        rgba[:, :, 3] = np.where(dif, 255, 0)
        opacos = int((rgba[:, :, 3] > 0).sum())
        if opacos == 0:
            print('    ERROR: la mascara sale vacia; NO SE ESCRIBE')
            malos += 1
            continue
        salida = GODOT / f'{nom}.png'
        Image.fromarray(rgba, 'RGBA').save(salida)
        # y se rele, porque guardar bien no significa que lo guardado sirva
        dentro = np.asarray(Image.open(salida))
        leidos = int((np.asarray(dentro)[:, :, 3] > 0).sum())
        if leidos != opacos:
            print(f'    ERROR: al releer el PNG quedaron {leidos} opacos de '
                  f'{opacos}; mal guardado')
            malos += 1
            continue
        print(f'    pixeles opacos escritos: {leidos}')
        print(f'    ancla: red_x {"+" if ax >= 0 else "-"} {abs(ax)} , '
              f'red_y {"+" if ay >= 0 else "-"} {abs(ay)}')
        print(f'    -> {salida}')

    if malos:
        print(f'\nFALLO: {malos} figura(s) no se han escrito bien')
        return 1
    print('\nLas dos figuras estan bien escritas (alpha con opacos).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
