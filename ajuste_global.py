"""
ajuste_global.py - AJUSTAR EL TAMANO DE CADA OBJETO CONTRA LA PANTALLA, A LA VEZ.

Lo que se ha medido hasta ahora, por separado:

  * el byte de atributos se lee bien: la paleta son los bits 1-3, y asi salen
    los mismos colores que hay en pantalla (obj17 con la paleta 4, obj82 con
    la 1, obj80/81 con la 0)  -> inferir_paleta.py
  * los tiles se leen bien en su sitio: la cabeza del jugador de cerca, tiles
    0 y 1 en (139,177), calza pixel a pixel con la pantalla  -> tiles_ascii.py
  * pero JUNTOS no llegan ni al 60 %, y el motivo es el TAMANO: con 16x16 el
    objeto 19 pintaria los tiles 6,7 en dos sitios distintos a la vez y la
    pantalla no puede ser las dos cosas.

Aqui NO se supone el tamano: se le da a cada objeto la paleta que ya se sabe
suya, se le prueban todos los tamanos posibles (y el de no pintar nada), y se
mide contra la pantalla con el mismo criterio de siempre (+1 si el pixel
coincide, -3 si pinto donde hay fondo). Se empieza con el tamano del bit de la
OAM y se recorre los objetos uno a uno repitiendo hasta que no mejora.

Si sale por encima del 95 %, la decodificacion esta validada y se puede usar
para extraer posturas de verdad.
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
TAMANOS = [(8, 8), (16, 16), (8, 16), (16, 8), (16, 32), (32, 16), (32, 32),
           (64, 64), None]

# Uso:
#   python ajuste_global.py                 -> pantalla30 + oam_f30 (estado B)
#   python ajuste_global.py 1               -> pantalla6_f1 + oam6_f1 (estado A)
#   python ajuste_global.py 1 --estricto    -> sin mover NINGUNA x
Estricto = '--estricto' in sys.argv
_ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
FRAME = _ARGS[0] if _ARGS else None


def posibles_x(o):
    """La X de la OAM son 9 bits. Si el bit alto esta puesto, el juego puede
    querer decir que el sprite esta a la izquierda de la pantalla (numero
    negativo) o escondido a la derecha. Se prueban las dos cosas.

    Ademas se prueban +/-1 y +/-2 pixeles. NO porque se pueda hacer en la
    SNES (no se puede: la X es la que es) sino para responder a una duda
    concreta de la medicion: al pintar el objeto 82 SUETO, su contenido
    calza un pixel a la izquierda de donde dice la OAM, mientras que su
    cabeza (obj81) y su zapato (obj83) calzan exactamente en su sitio. Como
    aqui se puntua COMPONIENDO todas las capas (con obj80 y encima y
    tapando lo que toca), si el -1 sigue ganando la duda esta servida: si
    pierde, el -1 era un espejismo de pintar el objeto solo.
    """
    x = o['x']
    if Estricto:
        # sin el mas menos uno: solo la X de la OAM. Es la prueba dura de la
        # decodificacion: si con esto se llega a casi todos los pixeles, los
        # tiles, las paletas y el +16 de fila estan bien y lo que sobre son
        # casos sueltos (el objeto 82 del frame 8, los zapatos 22 y 84).
        return [x - 512] if x >= 256 else [x]
    base = [x - 512, x - 256, x] if x >= 256 else [x]
    for extra in (x - 1, x + 1, x - 2, x + 2):
        if extra not in base and -8 <= extra < 256:
            base.append(extra)
    # que se pruebe antes la X de la OAM, por si hay empate
    return sorted(set(base), key=lambda v: abs(v - x))


def pintar(o, cgram, vram, tam, xoff=0):
    """Devuelve (color, mascara) de SOLO este objeto, o None si no pinta."""
    if tam is None:
        return None
    ancho, alto = tam
    img = Image.new('RGBA', (256, 224), (0, 0, 0, 0))
    px = img.load()
    nx, ny = ancho // 8, alto // 8
    for fy in range(ny):
        for fx in range(nx):
            # la fila de abajo de un sprite grande NO esta a +2 tiles: esta a
            # +16 (comprobado caja por caja en buscar_tile.py: los objetos 17,
            # 19, 20, 80, 81 y 82 pintan sus tiles T,T+1 arriba y T+16,T+17
            # abajo, y las casillas calzan todas)
            t = o['tile'] + fy * 16 + fx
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
                    sx, sy = o['x'] + xoff + lx, o['y'] + ly
                    if not (0 <= sx < 256 and 0 <= sy < 224):
                        continue
                    c = SR.color(cgram, 128 + o['pal'] * 16 + v)
                    px[sx, sy] = (c[0], c[1], c[2], 255)
    a = np.asarray(img.convert('RGB')).astype(int)
    m = np.asarray(img.split()[-1]) > 0
    if not m.any():
        return None
    return a, m


def puntuar(capas, pan, fondo):
    """Compone las capas y puntua.

    Cada capa viene ya como (mascara, acierta, estorba): acierta = el color de
    esa capa coincide con la pantalla, estorba = pinta donde hay fondo. Como
    solo se ve la capa de arriba, se va de arriba abajo: en la OAM EL INDICE
    MENOR QUEDA ENCIMA (obj80 tapa a obj82, por eso la raqueta del 80 se ve
    encima de la camiseta del 82), y las capas vienen ordenadas de indice
    menor a mayor, asi que la PRIMERA que cubre un pixel es la que decide.

    (Estaba al reves: se recorria de abajo arriba y ganaba el objeto de
    abajo; por eso salian 68 pixeles fallidos en el frame 1 cuando en
    realidad solo fallan 5.)  `pan` y `fondo` no se usan: el criterio ya
    viene calculado en cada capa.
    """
    pintado = np.zeros((224, 256), dtype=bool)
    bien_m = np.zeros((224, 256), dtype=bool)
    mal_m = np.zeros((224, 256), dtype=bool)
    for c in capas:
        m, ok, malo = c['m'], c['ok'], c['malo']
        sel = m & ~pintado
        bien_m |= ok & sel
        mal_m |= malo & sel
        pintado |= m
    return (int(bien_m.sum()) - 3 * int(mal_m.sum()),
            int(bien_m.sum()), int(mal_m.sum()), int(pintado.sum()))


def main() -> None:
    oam, cgram, vram = SR.leer_datos()
    if FRAME:
        ruta_oam = DATOS / f'oam6_f{FRAME}.bin'
        ruta_pan = DATOS / f'pantalla6_f{FRAME}.png'
        sufijo = f'_f{FRAME}'
    else:
        ruta_oam = DATOS / 'oam_f30.bin'
        ruta_pan = DATOS / 'pantalla30.png'
        sufijo = ''
    if ruta_oam.exists():
        oam = ruta_oam.read_bytes()
    objs = SR.objetos(oam)

    pan = Image.open(ruta_pan).convert('RGB')
    if pan.size != (256, 224):
        pan = pan.resize((256, 224), Image.NEAREST)
    pan = np.asarray(pan).astype(int)

    paletas = [[SR.color(cgram, 128 + p * 16 + k) for k in range(16)]
               for p in range(8)]
    colores_sprite = {c for p in range(8) for c in paletas[p]}
    fondo = set()
    for y in range(224):
        for x in range(256):
            c = tuple(int(v) for v in pan[y, x])
            if c not in colores_sprite:
                fondo.add(c)
    fondo_bool = np.zeros((224, 256), dtype=bool)
    for y in range(224):
        for x in range(256):
            if tuple(int(v) for v in pan[y, x]) in fondo:
                fondo_bool[y, x] = True

    vivos = [o for o in objs
             if (o['x'] or o['y'] or o['attr']) and o['y'] < 224]
    modo = 'ESTRICTO (sin mover ninguna x)' if Estricto else 'con x +/- 1,2'
    print(f'=== {ruta_pan.name} + {ruta_oam.name}  [{modo}] ===')
    print(f'{len(vivos)} objetos en pantalla')

    # tamano inicial: el del bit de la OAM
    tams = {}
    xs = {}
    for o in vivos:
        tams[o['idx']] = (16, 16) if o['grande'] else (8, 8)
        xs[o['idx']] = 0

    cache = {}

    def capa(i, tam, xoff):
        key = (i, tam, xoff)
        if key not in cache:
            r = pintar(objs[i], cgram, vram, tam, xoff)
            if r is None:
                cache[key] = None
            else:
                a, m = r
                iguales = (np.abs(a - pan).sum(axis=2) == 0)
                cache[key] = {'m': m, 'ok': m & iguales,
                              'malo': m & ~iguales & fondo_bool, 'a': a,
                              'idx': i}
        return cache[key]

    def todo():
        out = []
        for o in vivos:
            c = capa(o['idx'], tams[o['idx']], xs[o['idx']])
            if c is not None:
                out.append(c)
        return out

    mejor_total, bien, mal, pix = puntuar(todo(), pan, fondo)
    print(f'inicio: puntuacion {mejor_total}  bien {bien}  mal {mal}  '
          f'pixeles {pix}')

    base = {o['idx']: ((16, 16) if o['grande'] else (8, 8)) for o in vivos}

    for vuelta in range(3):
        cambios = []
        for o in vivos:
            i = o['idx']
            orig = (tams[i], xs[i])
            mejor_tam, mejor_dx = orig
            for tam in TAMANOS:
                for xoff in posibles_x(o):
                    dx = xoff - o['x']
                    if tam == mejor_tam and dx == mejor_dx:
                        continue
                    tams[i], xs[i] = tam, dx
                    t, b, m, p = puntuar(todo(), pan, fondo)
                    if t > mejor_total:
                        mejor_total, bien, mal, pix = t, b, m, p
                        mejor_tam, mejor_dx = tam, dx
            tams[i], xs[i] = mejor_tam, mejor_dx
            if (mejor_tam, mejor_dx) != orig:
                cambios.append((i, orig, (mejor_tam, mejor_dx)))
        for i, antes, despues in cambios:
            print(f'  vuelta {vuelta}: obj{i} {antes[0]} x{antes[1]:+d} -> '
                  f'{despues[0]} x{despues[1]:+d}')
        print(f'  vuelta {vuelta}: puntuacion {mejor_total}  bien {bien}  '
              f'mal {mal}  pixeles {pix}')
        if not cambios:
            break

    print(f'\nFINAL: puntuacion {mejor_total}  bien {bien}  mal {mal}  '
          f'pixeles de sprite {pix}')

    # desglose: de cada objeto, cuantos de sus pixeles son la capa que se ve
    # y cuantos de esos NO coinciden con la pantalla (y si ademas caen sobre
    # fondo o sobre otro color de sprite). Solo asi se sabe que objeto queda
    # por arreglar, porque en el total todo se mezcla.
    print('desglose por objeto (solo lo que queda a la vista):')
    visto = np.zeros((224, 256), dtype=bool)
    filas = []
    for c in todo():                 # de arriba abajo: el indice bajo gana
        sel = c['m'] & ~visto
        ok = c['ok'] & sel
        filas.append((c['idx'], int(sel.sum()), int(ok.sum()),
                      int((c['malo'] & sel).sum())))
        visto |= c['m']
    filas.sort(key=lambda f: (f[2] - f[1], -f[0]))
    for idx, total, ok, sobre_fondo in filas:
        if total == 0:
            print(f'  obj{idx:3d}: no se ve ningun pixel')
            continue
        fallo = total - ok
        marca = ''
        if fallo:
            marca = f'   <== {fallo} NO coinciden' + \
                (f' ({sobre_fondo} sobre fondo)' if sobre_fondo else '')
        print(f'  obj{idx:3d}: {total:3d} visibles  {ok:3d} exactos  '
              f'{fallo:3d} distintos{marca}')
    print('tamanos finales (lo que dice la OAM | lo que calza):')
    for o in vivos:
        i = o['idx']
        marca = ''
        if tams[i] != base[i]:
            marca += '  <== tamano distinto del bit'
        if xs[i] != 0:
            marca += f'  <== x desplazada {xs[i]:+d}'
        print(f'  obj{i:3d} pal{o["pal"]} tile{o["tile"]:4d} '
              f'{o["x"]:4d},{o["y"]:4d} -> {base[i]} | {tams[i]}{marca}')

    # guardar la imagen final
    comp = np.zeros((224, 256, 3), dtype=np.uint8)
    masc = np.zeros((224, 256), dtype=bool)
    for c in todo():            # igual que en puntuar: el indice bajo gana
        m, a = c['m'], c['a']
        sel = m & ~masc
        comp[sel] = a[sel]
        masc |= m
    Image.fromarray(comp).resize((768, 672), Image.NEAREST).save(
        SR.SALIDA / f'ajuste_global{sufijo}.png')
    print(f'-> salida/ajuste_global{sufijo}.png')

    # mapa de diferencias: que falta y que sobra
    dif = np.abs(comp.astype(int) - pan).sum(axis=2)
    pantalla_sprite = np.zeros((224, 256), dtype=bool)
    for y in range(224):
        for x in range(256):
            if tuple(int(v) for v in pan[y, x]) in colores_sprite:
                pantalla_sprite[y, x] = True
    no_pintado = pantalla_sprite & ~masc
    pintado_mal = masc & (dif > 0)
    print(f'pixeles de pantalla que parecen sprite y NO pinto: '
          f'{int(no_pintado.sum())}')
    print(f'pixeles que pinto y no coinciden: {int(pintado_mal.sum())}')

    salida = pan.copy().astype(np.uint8)
    salida[pantalla_sprite & ~masc] = (255, 0, 255)      # magenta: falta
    salida[masc & (dif > 0)] = (255, 0, 0)                # rojo: sobra/falla
    Image.fromarray(salida).resize((768, 672), Image.NEAREST).save(
        SR.SALIDA / f'ajuste_diferencia{sufijo}.png')
    print(f'-> salida/ajuste_diferencia{sufijo}.png  (magenta = me falta, '
          'rojo = lo pinto mal)')

    # recortes ampliados: pantalla al lado de lo que decodifica la OAM
    recortes = {'lejos': (42, 12, 74, 52), 'cerca': (130, 172, 166, 216),
                'arbitro': (0, 78, 26, 126)}
    for nombre, (x0, y0, x1, y1) in recortes.items():
        izq = pan[y0:y1, x0:x1].astype(np.uint8)
        der = comp[y0:y1, x0:x1]
        ancho, alto = x1 - x0, y1 - y0
        lienzo = np.zeros((alto, ancho * 2 + 4, 3), dtype=np.uint8)
        lienzo[:, :ancho] = izq
        lienzo[:, ancho + 4:] = der
        esc = 8
        Image.fromarray(lienzo).resize(
            (lienzo.shape[1] * esc, alto * esc), Image.NEAREST).save(
            SR.SALIDA / f'zoom_{nombre}{sufijo}.png')
        print(f'-> salida/zoom_{nombre}{sufijo}.png  (izquierda pantalla, '
              f'derecha OAM)')


if __name__ == '__main__':
    main()
