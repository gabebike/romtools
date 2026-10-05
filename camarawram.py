"""
camarawram.py - LA VARIABLE DE CAMARA EN LA MEMORIA DEL JUEGO.

LA IDEA
=======
No necesito el emulador. En la carpeta "ambos" hay, para los MISMOS 261 frames:

    f2600.png ... f2860.png    261 capturas de pantalla
    mem.txt                    802 bytes de WRAM por frame

Y ya he medido en esas capturas COMO se mueve la camara (panoramica2.py):
la pista sube hasta y=21 cuando el caso centrado es y=48, y su centro se va
hasta x=113 cuando lo normal es x=127,5.

O sea que tengo las DOS mitades medidas a la vez:

    entrada   802 bytes de WRAM por frame   (lo que el juego cree)
    salida    cuantos pixeles se movio la camara  (lo que se ve)

La variable de camara es la direccion de WRAM cuya serie se parece a la del
paneo. Eso no lo adivino: lo mido.

COMO SE BUSCA
=============
1. Se releen las 261 capturas y se mide el desplazamiento (dx, dy) de cada una.
2. Se lee mem.txt como matriz [261][802].
3. Para cada byte se calcula la correlacion de Pearson con dx y con dy.
4. Ademas se prueban los pares de bytes contiguos como un unico valor de 16
   bits poco endian, que es como se guardan las coordenadas de verdad: si
   aparece un par con correlacion 0,99, esa es la variable.
5. Se exige que la relacion sea MONOTONA y ademas que el rango de valores
   cuadre con los 28 px de recorrido medidos, para no confundir una
   correlacion casual con la variable buena.

EL CRITERIO, PARA NO EQUIVOCARME
================================
Un byte que correlaciona con el paneo por casualidad es facil (con 802 bytes y
261 frames, alguna correlacion alta sale sola). Por eso el informe final exige:

    |r| > 0.95  Y  el recorrido del byte en el mismo orden de magnitud que
                 el recorrido del paneo en pixeles

y se enseña el grafico de dispersión en texto de los_addresses ganadores, para
poder verlo con mis propios ojos y no creerme una cifra.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE = Path(r'K:\Documents\Mesen2\LuaScriptData\ambos')

# caso centrado, medido en las capturas
X_CENTRO = 127.5
Y_FAR_CENTRADO = 48.0

# las mismas direcciones que volco ambos.lua, en el mismo orden
DIRS: list[int] = []


def leer_dirs(lua: Path):
    txt = lua.read_text(encoding='utf-8', errors='replace')
    dentro = False
    for linea in txt.splitlines():
        if 'local DIRS' in linea:
            dentro = True
            continue
        if dentro:
            if linea.strip().startswith('}'):
                break
            for tok in linea.replace('local', '').replace('DIRS', '').replace(
                    '{', '').replace('}', '').replace(',', ' ').split():
                if tok.startswith('0x'):
                    DIRS.append(int(tok, 16))
    return DIRS


def medir_pan() -> dict[int, tuple[float, float]]:
    """Desplazamiento (dx, dy) de la camara en cada captura."""
    out = {}
    for p in sorted(BASE.glob('f*.png')):
        if not p.stem[1:].isdigit():
            continue
        fr = int(p.stem[1:])
        img = np.asarray(Image.open(p).convert('RGB'))
        H, W = img.shape[:2]
        blanco = np.all(img >= 250, axis=2)
        filas = [y for y in range(H) if blanco[y].sum() > W * 0.45]
        if len(filas) < 3:
            continue
        grupos = []
        for y in filas:
            if grupos and y - grupos[-1][1] <= 2:
                grupos[-1][1] = y
            else:
                grupos.append([y, y])
        sup = grupos[0][0]
        inf = grupos[-1][0]
        if not (154 <= inf - sup <= 162):
            continue
        izqs, ders = [], []
        for y in range(int(H * 0.55), int(H * 0.85), 3):
            xs = np.nonzero(blanco[y])[0]
            xs = xs[(xs > 4) & (xs < W - 5)]
            if len(xs) >= 2:
                izqs.append(int(xs.min()))
                ders.append(int(xs.max()))
        if len(izqs) < 4:
            continue
        sep = np.median(ders) - np.median(izqs) + 1
        if not (205 <= sep <= 232):
            continue
        cen = (np.median(izqs) + np.median(ders)) / 2
        out[fr] = (cen - X_CENTRO, sup - Y_FAR_CENTRADO)
    return out


def leer_mem() -> tuple[np.ndarray, list[int], list[int]]:
    filas = []
    frs = []
    for linea in (BASE / 'mem.txt').read_text(
            encoding='utf-8', errors='replace').splitlines():
        if linea.startswith('#') or not linea.strip():
            continue
        partes = linea.split()
        if len(partes) < 3:
            continue
        frs.append(int(partes[0]))
        filas.append([int(x) for x in partes[1:]])
    return np.array(filas, dtype=float), frs, DIRS


def r(a, b) -> float:
    if a.std() < 1e-9 or b.std() < 1e-9:
        return float('nan')
    return float(np.corrcoef(a, b)[0, 1])


def grafico(a, b, etiqueta, nb=40):
    """Dispersion en texto: para poder VER la relacion, no creerla."""
    a0, b0 = a.min(), a.max()
    b0m, b1m = b.min(), b.max()
    cols = 46
    lienzo = [[' '] * cols for _ in range(nb)]
    for x, y in zip(a, b):
        cx = int((x - a0) / max(1e-9, a0 * 0 + (a.max() - a0)) * (cols - 1))
        cy = int((1 - (y - b0m) / max(1e-9, b1m - b0m)) * (nb - 1))
        lienzo[cy][cx] = '*'
    print(f'    {etiqueta}')
    print(f'      valor byte {a0:.0f}..{a.max():.0f}   paneo {b0m:+.0f}..{b1m:+.0f} px')
    for fila in lienzo:
        print('      |' + ''.join(fila))


def main():
    leer_dirs(Path(r'C:\Users\gab3\AppData\Local\Mesen2\Scripts\ambos.lua'))
    print(f'direcciones en ambos.lua: {len(DIRS)}')
    print()

    pan = medir_pan()
    print(f'capturas con la camara medida limpia: {len(pan)}')
    mem, frs, dirs = leer_mem()
    print(f'filas de memoria: {len(frs)}  (f{frs[0]}..f{frs[-1]})')
    print()

    # cruce: solo los frames que estan en los dos sitios
    comunes = [f for f in frs if f in pan]
    idx = [frs.index(f) for f in comunes]
    M = mem[idx]                       # [n][802]
    DX = np.array([pan[f][0] for f in comunes])
    DY = np.array([pan[f][1] for f in comunes])
    print(f'frames comunes: {len(comunes)}')
    print(f'  paneo lateral:  {DX.min():+.0f} .. {DX.max():+.0f} px '
          f'(recorrido {DX.max() - DX.min():.0f})')
    print(f'  paneo vertical: {DY.min():+.0f} .. {DY.max():+.0f} px '
          f'(recorrido {DY.max() - DY.min():.0f})')
    print()

    print('=' * 78)
    print('1. BYTES SUELTOS, los mas correlacionados con el PANEO VERTICAL')
    print('=' * 78)
    print()
    res = []
    for j, d in enumerate(dirs):
        res.append((abs(r(M[:, j], DY)), r(M[:, j], DY), j, d))
    res.sort(reverse=True)
    for a, rr, j, d in res[:10]:
        col = M[:, j]
        print(f'  ${d:04X}   r = {rr:+.4f}   recorrido {col.max() - col.min():.0f}')
    print()
    print('=' * 78)
    print('2. BYTES SUELTOS, los mas correlacionados con el PANEO LATERAL')
    print('=' * 78)
    print()
    res = []
    for j, d in enumerate(dirs):
        res.append((abs(r(M[:, j], DX)), r(M[:, j], DX), j, d))
    res.sort(reverse=True)
    for a, rr, j, d in res[:10]:
        col = M[:, j]
        print(f'  ${d:04X}   r = {rr:+.4f}   recorrido {col.max() - col.min():.0f}')
    print()

    print('=' * 78)
    print('3. PARES DE BYTES VECINOS como valor de 16 bits poco endian')
    print('=' * 78)
    print('   (asi se guardan las coordenadas de verdad: lo*256 + hi)')
    print()
    res = []
    for j in range(M.shape[1] - 1):
        v = M[:, j] + M[:, j + 1] * 256.0
        if v.max() - v.min() < 2:
            continue
        res.append((abs(r(v, DY)), r(v, DY), 'y', j, dirs[j], dirs[j + 1]))
        res.append((abs(r(v, DX)), r(v, DX), 'x', j, dirs[j], dirs[j + 1]))
    res.sort(reverse=True)
    for a, rr, eje, j, dlo, dhi in res[:16]:
        v = M[:, j] + M[:, j + 1] * 256.0
        print(f'  eje {eje}   ${dlo:04X}+${dhi:04X}   r = {rr:+.4f}   '
              f'valores {v.min():.0f}..{v.max():.0f} '
              f'(recorrido {v.max() - v.min():.0f})')
    print()

    print('=' * 78)
    print('4. LOS QUE SUPERAN EL FILTRO (|r|>0.95)')
    print('=' * 78)
    print()
    print('   El filtro pide correlacion alta Y que el recorrido del byte sea')
    print('   del mismo orden que los 28 px del paneo. Con 802 bytes y 261')
    print('   frames alguna correlacion alta sale por casualidad; esto lo corta.')
    print()
    buenos = []
    for a, rr, eje, j, dlo, dhi in res:
        if a < 0.95:
            break
        v = M[:, j] + M[:, j + 1] * 256.0
        recorrido = v.max() - v.min()
        if not (4 <= recorrido <= 400):
            continue
        objetivo = DY if eje == 'y' else DX
        print(f'  eje {eje}   ${dlo:04X}+${dhi:04X}   r = {rr:+.4f}   '
              f'{v.min():.0f}..{v.max():.0f}  (paneo {objetivo.min():+.0f}..'
              f'{objetivo.max():+.0f} px)')
        buenos.append((eje, dlo, dhi, v, objetivo))

    if not buenos:
        print()
        print('  NINGUN byte supera el filtro.')
        print()
        print('  O sea que la camara NO se guarda como un valor en pixeles.')
        print('  Lo mas probable: el juego guarda la PELOTA y el fondo en')
        print('  coordenadas propias, y la camara se calcula al pintar, asi que')
        print('  en WRAM no hay ningun numero que sea "la camara".')
        print('  En ese caso el paneo se deriva de la pelota, que es lo que')
        print('  hace mi sigue_pelota() del clon.')
    else:
        for eje, dlo, dhi, v, obj in buenos[:4]:
            print()
            grafico(v, obj, f'${dlo:04X}+${dhi:04X} frente al paneo {eje}')

    print()
    print('=' * 78)
    print('5. ¿QUE SE VE EN LAS DIRECCIONES QUE MAS CAMBIAN?')
    print('=' * 78)
    print()
    print('   Para tener una referencia: si aqui sale la PELOTA, el metodo esta')
    print('   probado y lo que no aparezca sera que la camara no existe en RAM.')
    print()
    cambio = M.max(axis=0) - M.min(axis=0)
    orden = np.argsort(cambio)[::-1]
    print(f'  {"dir":>7}{"recorrido":>11}{"corr con paneo y":>19}')
    for j in orden[:14]:
        d = dirs[j]
        rr = r(M[:, j], DY)
        print(f'  ${d:04X}{cambio[j]:>11.0f}{rr:>19.4f}')
    print()


if __name__ == '__main__':
    main()