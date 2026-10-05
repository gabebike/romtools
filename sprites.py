"""
sprites.py - la caja exacta de cada personaje, y si su tamano crece con la
profundidad como la pista.

Lo medido hasta ahora:
  * Altura de un personaje segun la fila donde apoya:
      y~90  -> 27-28 px      y~152 -> 30 px      y~196 -> 30 px
    El ancho de la pista en esas filas es 199, 213 y 219 px.
    30/27 = 1.111 y 219/199 = 1.100: coinciden. Es decir que el sprite crece
    con la MISMA ley que el ancho de la pista, que es lo que debe pasar en una
    proyeccion.
  * Eso da la altura del personaje en pixeles en cada fila. Con el ancho real
    de la pista ahi se pasa a metros.

Lo que falta: cual es el ancho real de la pista (si la linea que veo es la de
dobles o la de simples) y si el sprite tiene la misma proporcion en todas las
profundidades. Este script recorta cada personaje y lo mide pixel a pixel.
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')
SALIDA = Path(r'K:\Documents\Proyecto predeterminado\romtools\salida')

VERDE_PISTA = [
    (90, 132, 115), (107, 156, 132), (156, 198, 181), (140, 181, 165),
    (66, 107, 90), (132, 173, 156), (115, 156, 140), (156, 206, 181),
    (173, 222, 198), (0, 156, 41), (0, 123, 24), (49, 173, 74),
    (49, 206, 90), (66, 189, 90), (66, 222, 107),
]
GRIS = [(0, 0, 0), (41, 41, 41), (41, 41, 66), (132, 107, 82), (165, 165, 165),
        (189, 189, 189), (214, 214, 214), (255, 255, 255), (165, 66, 66),
        (181, 115, 41), (206, 140, 66), (239, 173, 99)]


def mascara(img, colores):
    m = np.zeros(img.shape[:2], dtype=bool)
    for c in colores:
        m |= np.all(img == np.array(c, dtype=np.uint8), axis=2)
    return m


def componentes(mask, minimo=20):
    H, W = mask.shape
    et = np.zeros((H, W), dtype=np.int32)
    act = 0
    for sy in range(H):
        for sx in range(W):
            if not mask[sy, sx] or et[sy, sx]:
                continue
            act += 1
            et[sy, sx] = act
            pila = [(sy, sx)]
            celdas = []
            while pila:
                y, x = pila.pop()
                celdas.append((y, x))
                for dy in (-1, 0, 1):
                    ny = y + dy
                    if ny < 0 or ny >= H:
                        continue
                    for dx in (-1, 0, 1):
                        nx = x + dx
                        if 0 <= nx < W and mask[ny, nx] and not et[ny, nx]:
                            et[ny, nx] = act
                            pila.append((ny, nx))
            if len(celdas) >= minimo:
                ys = [c[0] for c in celdas]
                xs = [c[1] for c in celdas]
                yield act, celdas, min(xs), max(xs), min(ys), max(ys)


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    paso = max(1, len(frames) // 150)
    sel = frames[::paso][:150]

    # El sprite de un personaje = su color de ropa (saturado) + su sombra
    # oscura. La pista son los verdes. Los modos de color del fondo estan en
    # y<40 o y>215. Aqui se separa por el color de la ropa, que siempre es
    # saturado (max-min grande) y no verde.
    medidas = []
    for fr in sel:
        img = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'))
        H, W = img.shape[:2]
        rr, gg, bb = (img[:, :, i].astype(int) for i in range(3))
        mx = np.maximum(np.maximum(rr, gg), bb)
        mn = np.minimum(np.minimum(rr, gg), bb)
        saturado = (mx - mn) > 55
        # excluye los verdes de pista
        no_verde = ~((gg >= rr + 8) & (gg >= bb + 4))
        mask = saturado & no_verde
        mask[:42, :] = False
        mask[212:, :] = False
        mask[:, :4] = False
        mask[:, -4:] = False
        for _et, celdas, x0, x1, y0, y1 in componentes(mask, 20):
            # quitar la racket suelta (mancha pequena) ya agrupada
            medidas.append(dict(fr=fr, x0=x0, x1=x1, y0=y0, y1=y1,
                                ancho=x1 - x0 + 1, alto=y1 - y0 + 1,
                                pie=y1, n=len(celdas)))

    print(f'{len(medidas)} manchas de ropa/sombra en {len(sel)} capturas')
    print()
    print('=== la ALTURA de la mancha, quantizada ===')
    print('si el juego usa pocos tamanos de sprite, sale en escalones')
    c = Counter(d['alto'] for d in medidas)
    for a, n in sorted(c.items()):
        if n >= 8:
            print(f'  alto {a:3d} px: {n:4d} manchas  {"#" * min(70, n // 2)}')

    print()
    print('=== la RELACION alto/ancho ===')
    m = [d for d in medidas if d['ancho'] >= 8]
    rel = Counter(round(d['alto'] / d['ancho'], 1) for d in m)
    for k, n in sorted(rel.items()):
        if n >= 10:
            print(f'  {k:4.1f}: {n:4d}  {"#" * min(70, n // 2)}')

    print()
    print('===sprite completo (con sombra) por fila del pie ===')
    print('se toman solo las manchas con alto entre 24 y 34, que son los')
    print('personajes de pie, y se agrupa por la fila donde apoyan')
    grupos = defaultdict(list)
    for d in medidas:
        if 24 <= d['alto'] <= 34 and 10 <= d['ancho'] <= 24:
            grupos[d['pie'] // 6 * 6].append(d)
    print(f'{"pie y":>6}{"n":>5}{"alto":>6}{"ancho":>7}{"rel":>6}   barra')
    for pie in sorted(grupos):
        g = grupos[pie]
        alt = int(np.median([d['alto'] for d in g]))
        anc = int(np.median([d['ancho'] for d in g]))
        print(f'{pie:>6}{len(g):>5}{alt:>6}{anc:>7}{alt / anc:>6.2f}'
              f'   {"#" * min(60, len(g))}')

    print()
    print('=== de pixeles a metros ===')
    print('El ancho de la pista en pixeles se midio a mano: 192 px en y=50 y')
    print('222 px en y=208. Con una ley lineal entre esas dos filas:')
    print()
    print(f'{"y":>5}{"ancho px":>10}{"sprite px":>11}{"m si 10.97":>12}'
          f'{"m si 8.23":>11}')
    medidas2 = []
    for d in medidas:
        if 24 <= d['alto'] <= 34 and 10 <= d['ancho'] <= 24:
            medidas2.append(d)
    for y in (60, 80, 100, 120, 140, 160, 180, 200):
        t = (y - 50) / (208 - 50)
        anc_pista = 192 + (222 - 192) * t
        sel2 = [d for d in medidas2 if abs(d['pie'] - y) <= 4]
        if not sel2:
            continue
        alt = np.median([d['alto'] for d in sel2])
        print(f'{y:>5}{anc_pista:>10.1f}{alt:>11.0f}'
              f'{alt / (anc_pista / 10.97):>12.2f}'
              f'{alt / (anc_pista / 8.23):>11.2f}')
    print()
    print('Un sprite de 1.5 m de alto encaja con un personaje de dibujos.')
    print('Un sprite de 1.1 m NO encaja con una persona, asi que la pista')
    print('no puede estar dibujada a 8.23 m de ancho si el sprite es humano.')

    print()
    print('=== recortes de los personajes, para verlos de verdad ===')
    SALIDA.mkdir(exist_ok=True)
    mejor = max(medidas2, key=lambda d: d['ancho'] * d['alto'])
    img = np.asarray(Image.open(DIR / f"f{mejor['fr']}.png").convert('RGB'))
    y0 = max(0, mejor['y0'] - 4)
    y1 = min(img.shape[0], mejor['y1'] + 4)
    x0 = max(0, mejor['x0'] - 4)
    x1 = min(img.shape[1], mejor['x1'] + 4)
    c = img[y0:y1, x0:x1]
    f = 10
    Image.fromarray(c).resize(((x1 - x0) * f, (y1 - y0) * f), Image.NEAREST)\
        .save(SALIDA / 'personaje_x10.png')
    print(f'  f{mejor["fr"]}: x {x0}-{x1}, y {y0}-{y1}  '
          f'({x1 - x0} x {y1 - y0} px) -> {SALIDA / "personaje_x10.png"}')


if __name__ == '__main__':
    main()
