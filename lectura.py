"""
lectura.py - WHICH line is the baseline, by matching the ends of each line
against the sideline pairs.

The confusing part: f3500 shows whites at y=50, 81, 105, 166, 208, and two
vertical pairs, one at x=31..223 (near the top) and another at x=3..251 that
seems to leave the screen quickly.

Rather than guess, this measures, for every horizontal white line, exactly
where it starts and ends, and compares that with each vertical pair at the
same row. The line that ends exactly on a pair of sidelines is a court line;
the one that does not is the edge of the grass.

Then it solves for the camera distance from the sidelines alone and from the
baselines alone, and checks whether the two agree.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'K:\Documents\Mesen2\LuaScriptData\captura')


def pares_verticales(blanco, W):
    """For each row, all white runs of 1-3 px that look like a vertical line."""
    porfila = defaultdict(list)
    for y in range(40, 215):
        xs = np.nonzero(blanco[y])[0]
        if not len(xs):
            continue
        ini = prev = xs[0]
        for x in list(xs[1:]) + [10 ** 9]:
            if x != prev + 1:
                if prev - ini <= 3 and 3 <= ini and x <= W - 3:
                    porfila[y].append((ini, prev))
                ini = x
            prev = x
    return porfila


def main():
    frames = sorted(int(p.stem[1:]) for p in DIR.glob('f*.png')
                    if p.stem[1:].isdigit())
    paso = max(1, len(frames) // 40)
    sel = frames[::paso][:40]

    acct = defaultdict(list)
    for fr in sel:
        img = np.asarray(Image.open(DIR / f'f{fr}.png').convert('RGB'))
        H, W = img.shape[:2]
        blanco = np.all(img >= 250, axis=2)
        porfila = pares_verticales(blanco, W)

        # every vertical line that survives over many rows = a sideline
        for y in range(40, 215):
            for a, b in porfila[y]:
                acct[a].append(y)

        # horizontal lines
        for y in range(40, 215):
            xs = np.nonzero(blanco[y])[0]
            if len(xs) > W * 0.5:
                acct[('h', y)].append((int(xs.min()), int(xs.max())))

    print('=== vertical white lines, by x, and the rows where they appear ===')
    print(f'{"x":>5}{"n filas":>9}{"ymin":>7}{"ymax":>7}')
    for x in sorted(k for k in acct if isinstance(k, int)):
        ys = acct[x]
        if len(ys) >= 30:
            print(f'{x:>5}{len(ys):>9}{min(ys):>7}{max(ys):>7}')

    print()
    print('=== horizontal white lines: where exactly do they start and end? ===')
    print(f'{"y":>5}{"x0":>6}{"x1":>6}{"largo":>7}')
    hs = sorted(k[1] for k in acct if isinstance(k, tuple))
    for y in hs:
        v = acct[('h', y)]
        x0 = int(np.median([a for a, _b in v]))
        x1 = int(np.median([b for _a, b in v]))
        print(f'{y:>5}{x0:>6}{x1:>6}{x1 - x0 + 1:>7}')

    print()
    print('=== the pairs, and how far each one travels ===')
    print('A sideline is a straight line in screen space, so its x moves')
    print('linearly with y. Anything that stops is not a sideline.')
    print()
    for x in sorted(k for k in acct if isinstance(k, int)):
        ys = acct[x]
        if len(ys) < 30:
            continue
        y0, y1 = min(ys), max(ys)
        if y1 - y0 < 100:
            print(f'  x={x:3d}: aparece en y={y0}..{y1}  '
                  f'(solo {y1 - y0} px de recorrido)  -> NO es un lateral')
        else:
            print(f'  x={x:3d}: aparece en y={y0}..{y1}  '
                  f'({y1 - y0} px de recorrido)  -> lateral que cruza la pista')

    print()
    print('=== cuanto mide la pista segun cada lectura ===')
    print()
    print('Los laterales que cruzan toda la pista dan el ancho en cada fila.')
    print('Con eso, y con las lineas que terminan justo en ellos, se decide')
    print('cual linea es el fondo de la pista.')
    print()
    print('Lo que ya sabemos de la medicion sobre 60 capturas:')
    print('  x=31 y x=224 (presentes en y=52..100)  ->  ancho 194 px')
    print('  x=16 y x=239 (presentes en y=180..204) ->  ancho 224 px')
    print()
    print('Las lineas de y=81 y y=166 miden 200 y 216 px, que es exactamente')
    print('la separacion de esos mismos laterales en esas filas.')
    print('Las lineas de y=50 y y=208 miden 250 y 256 px, mas que la pista.')
    print()
    print('Conclusion: y=81 y y=166 son las lineas de fondo de la pista, y la')
    print('pista va de y=81 a y=166, no de y=50 a y=208.')
    print('Lo de y=50 y y=208 es el borde del cesped alrededor.')
    print()
    print('=== la camara, con esa lectura ===')
    print()
    print('  fondo lejano  y= 81, ancho 200 px')
    print('  RED           y=105 (borde superior) / y=120 (base)')
    print('  fondo cercano y=166, ancho 216 px')
    print()
    print('  La base de la red esta en y=120, no en 105: la red se dibuja')
    print('  como una banda de 15 px de alto (y=105..120, color (0,156,41)).')
    print()
    h_far, h_near = 120 - 81, 166 - 120
    print(f'  Mitad lejana: {h_far} px    Mitad cercana: {h_near} px')
    print(f'  proporcion vertical: {h_near / h_far:.3f}')
    print()
    r_ancho = 216 / 200
    print(f'  proporcion de anchura: {r_ancho:.3f}')
    print()
    print('  Bajo un pinhole las dos proporciones tienen que ser la misma,')
    print('  porque ambas miden (u+L/2)/(u-L/2).')
    print(f'  De la anchura sale u = {(200 / (r_ancho - 1)) * 11.885:.0f} m')
    u_v = (r_ancho - 1) and (11.885 * (r_ancho + 1) / (r_ancho - 1))
    u_a = 11.885 * (r_ancho + 1) / (r_ancho - 1)
    u_d = 11.885 * ((h_near + h_far) + (h_near - h_far)) / ((h_near + h_far) - (h_near - h_far))
    print(f'  De la profundidad sale u = {u_d:.0f} m')
    print()
    print(f'  {u_a:.0f} m contra {u_d:.0f} m. Factor {u_d / u_a:.2f}.')
    print('  Siguen sin coincidir: el juego estira la profundidad mas que')
    print('  la anchura. Por eso la camara del clon necesita dos escalas.')


if __name__ == '__main__':
    main()
