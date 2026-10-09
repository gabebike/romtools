"""
extraer_sprites.py - SACA LOS SPRITES DEL ROM COMO PNG PARA GODOT.

Con la decodificacion ya validada (tile en la direccion de la OAM, fila de
abajo a +16, paleta en los bits 1-3 y X de 9 bits) este script compone cada
personaje SOLO con sus objetos, le quita el fondo y guarda el PNG tal cual,
sin escalar ni tocarle un pixel. La prueba de que esta bien es que al pegarlo
encima de la captura del emulador no se vea costura: sale una imagen
`ver_*.png` con la captura a la izquierda y mi render a la derecha.

Uso:  python extraer_sprites.py [frame]   -> por omision, frame 1
      (el frame 1 es el que calza entero: el volcado de VRAM es de los
      frames 1 y 5, y el 8 ya trae otra pose en los mismos tiles)

GRUPOS = quien compone quien. Se ha medido viendo quien tapa a quien y que
tiles usa cada uno:

  cerca   objetos  8, 9, 16..22  -> el jugador de abajo a la derecha
  lejos   objetos 80, 81, 82-84  -> el jugador de arriba a la izquierda
  borde_izq  objetos 64, 65, 66  -> figura a la izquierda (x = -6)
  borde_der  objetos 56..60      -> figura a la derecha  (x = 252)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import sprites_rom as SR   # noqa: E402

DATOS = Path(r'K:\Documents\Mesen2\LuaScriptData\Example')
GODOT = Path(r'K:\Documents\Proyecto predeterminado\smash-tennis-godot'
             r'\assets\sprites')
PALBASE = 128

## EL OBJETO 8 ES LA PELOTA Y EL 9 SU SOMBRA, Y ESTA MEDIDO:
##
##   obj8  (150,191) tile 130, 8x8  -> 12 pixeles pintados, y en la captura
##         hay EXACTAMENTE 12 pixeles (189,173,0) en x152-155 y193-196, que es
##         el circulo de 4 px medido en orig400.png. Los 12 coinciden: es ella.
##   obj9  (150,207) tile 131, 8x8  -> 11 pixeles, MISMO x que la pelota y 16
##         pixeles mas abajo, con el fondo en y215, que es la linea del suelo
##         del jugador cercano. O sea, la SOMBRA en el suelo, directamente
##         debajo. Que esten a la misma x y separadas 16 px es lo que hace que
##         a la altura se lea: la sombra esta donde esta el suelo.
GRUPOS = {
    'jugador_cerca': [16, 17, 18, 19, 20, 21, 22],
    'jugador_lejos': [80, 81, 82, 83, 84],
    'pelota': [8],
    'sombra_pelota': [9],
    'borde_izq': [64, 65, 66],
    'borde_der': [56, 57, 58, 59, 60],
}


def pintar(o, cgram, vram, x=None):
    """Color y mascara de un objeto, ya en su sitio de pantalla."""
    ancho, alto = (16, 16) if o['grande'] else (8, 8)
    img = Image.new('RGBA', (256, 224), (0, 0, 0, 0))
    px = img.load()
    ox = (o['x'] - 512 if o['x'] >= 256 else o['x']) if x is None else x
    for fy in range(alto // 8):
        for fx in range(ancho // 8):
            t = o['tile'] + fy * SR.FILA_ENTRE_FILAS + fx
            pat = SR.tile_4bpp(vram, SR.addr_tile(t))
            if pat is None:
                continue
            for yy in range(8):
                for xx in range(8):
                    v = int(pat[yy, xx])
                    if v == 0:
                        continue
                    lx, ly = fx * 8 + xx, fy * 8 + yy
                    if o['hflip']:
                        lx = ancho - 1 - lx
                    if o['vflip']:
                        ly = alto - 1 - ly
                    sx, sy = ox + lx, o['y'] + ly
                    if not (0 <= sx < 256 and 0 <= sy < 224):
                        continue
                    c = SR.color(cgram, PALBASE + o['pal'] * 16 + v)
                    px[sx, sy] = (c[0], c[1], c[2], 255)
    return (np.asarray(img.convert('RGB')).astype(int),
            np.asarray(img.split()[-1]) > 0)


def main() -> None:
    n = sys.argv[1] if len(sys.argv) > 1 else '1'
    oam, cgram, vram = SR.leer_datos()
    ruta = DATOS / f'oam6_f{n}.bin'
    if ruta.exists():
        oam = ruta.read_bytes()
    objs = SR.objetos(oam)

    pan = Image.open(DATOS / f'pantalla6_f{n}.png').convert('RGB')
    if pan.size != (256, 224):
        pan = pan.resize((256, 224), Image.NEAREST)
    pan_a = np.asarray(pan).astype(int)

    # ¿hay pelota en este frame? La pelota mide 4 px y es (189,173,0)
    bola = np.zeros((224, 256), dtype=bool)
    for y in range(224):
        for x in range(256):
            if tuple(int(v) for v in pan_a[y, x]) == (189, 173, 0):
                bola[y, x] = True
    if bola.any():
        ys, xs = np.nonzero(bola)
        print(f'pelota en pantalla: {int(bola.sum())} px en '
              f'x{xs.min()}-{xs.max()} y{ys.min()}-{ys.max()}')
    else:
        print('en este frame NO hay pelota (color 189,173,0) en pantalla')

    GODOT.mkdir(parents=True, exist_ok=True)
    for nombre, indices in GRUPOS.items():
        capas = []
        for i in indices:
            o = objs[i]
            if not (o['x'] or o['y'] or o['attr']) or o['y'] >= 224:
                continue
            a, m = pintar(o, cgram, vram)
            if m.any():
                capas.append((i, a, m))
        if not capas:
            print(f'{nombre}: vacio')
            continue

        # en la OAM el indice menor queda ENCIMA
        rgb = np.zeros((224, 256, 3), dtype=np.uint8)
        visto = np.zeros((224, 256), dtype=bool)
        for i, a, m in capas:
            sel = m & ~visto
            rgb[sel] = a[sel]
            visto |= m

        ys, xs = np.nonzero(visto)
        x0, x1 = int(xs.min()), int(xs.max())
        y0, y1 = int(ys.min()), int(ys.max())
        recorte = rgb[y0:y1 + 1, x0:x1 + 1]
        salida = Image.fromarray(recorte, 'RGB').convert('RGBA')
        # fondo transparente: solo lo que pintan los objetos
        alfa = np.zeros(recorte.shape[:2], dtype=np.uint8)
        alfa[visto[y0:y1 + 1, x0:x1 + 1]] = 255
        salida.putalpha(Image.fromarray(alfa, 'L'))
        salida.save(GODOT / f'{nombre}.png')

        # verificacion: captura al lado de mi render, ampliado
        esc = 6
        lienzo = np.zeros((y1 - y0 + 1, (x1 - x0 + 1) * 2 + 2, 3),
                          dtype=np.uint8)
        lienzo[:, :x1 - x0 + 1] = pan_a[y0:y1 + 1, x0:x1 + 1]
        lienzo[:, x1 - x0 + 3:] = recorte
        Image.fromarray(lienzo).resize(
            (lienzo.shape[1] * esc, lienzo.shape[0] * esc),
            Image.NEAREST).save(AQUI / 'salida' / f'ver_{nombre}.png')

        print(f'{nombre}: objetos {indices} -> {salida.size[0]}x'
              f'{salida.size[1]} px en pantalla x{x0}-{x1} y{y0}-{y1} '
              f'(ancla abajo-centro: {(x0 + x1) / 2:.1f},{y1}) '
              f'-> assets/sprites/{nombre}.png'
              f'  y salida/ver_{nombre}.png')

    # la pelota y su sombra, en ASCII, para que se vea la forma exacta
    print('\nPELOTA (obj8, tile 130) y SOMBRA (obj9, tile 131), '
          'fila por fila:')
    for etiqueta, idx in (('pelota', 8), ('sombra', 9)):
        o = objs[idx]
        a, m = pintar(o, cgram, vram)
        x0 = (o['x'] - 512 if o['x'] >= 256 else o['x'])
        print(f'  {etiqueta} en ({x0},{o["y"]}) pal{o["pal"]}:')
        for yy in range(8):
            fila = ''
            for xx in range(8):
                sx, sy = x0 + xx, o['y'] + yy
                if not m[sy, sx]:
                    fila += '.'
                else:
                    c = tuple(int(v) for v in a[sy, sx])
                    fila += 'O' if c == (189, 173, 0) else 'x'
            print(f'    y={o["y"] + yy:3d}  {fila}')
        if etiqueta == 'pelota':
            c = tuple(int(v) for v in a[o['y'] + 3, x0 + 3])
            print(f'    color de la pelota: {c}')
        else:
            c = tuple(int(v) for v in a[o['y'] + 4, x0 + 4])
            print(f'    color de la sombra: {c}')

    # el cuerpo de los personajes contra la captura, para el recuento
    print('\ncomprobacion pixel a pixel de cada grupo contra la captura:')
    for nombre, indices in GRUPOS.items():
        capas = [(i, *pintar(objs[i], cgram, vram)) for i in indices]
        capas = [(i, a, m) for i, a, m in capas
                 if not (objs[i]['y'] >= 224) and m.any()]
        visto = np.zeros((224, 256), dtype=bool)
        exacto = np.zeros((224, 256), dtype=bool)
        for i, a, m in capas:
            sel = m & ~visto
            exacto[sel] = (np.abs(a - pan_a).sum(axis=2) == 0)[sel]
            visto |= m
        n_v, n_e = int(visto.sum()), int(exacto.sum())
        print(f'  {nombre}: {n_e}/{n_v} pixeles exactos'
              f'  ({100.0 * n_e / max(n_v, 1):.1f} %)')


if __name__ == '__main__':
    main()
