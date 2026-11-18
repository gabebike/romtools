"""
camarawram2.py - ¿SON EXACTAMENTE LA CAMARA, O SOLO CORRELACIONAN?

POR QUE ESTE SEGUNDO PASO
=========================
camarawram.py encontro que $00A2, $00A6 y $00AE tienen un recorrido que
coincide EXACTO con el del paneo (10 px y 28 px) y correlacionan fuerte. Pero
correlacion alta no es lo mismo que ser la variable: con 802 bytes y 261 frames
alguna correlacion sale por casualidad, y ademas mi paneo medido esta
CUANTIZADO a pixeles enteros por la deteccion de la linea.

El que no falla nunca es el tester FINAL: si un byte ES la posicion de la
camara, entonces byte + K = -desplazamiento con una constante K entera, para
los 261 frames, SIN FALLAR UNO. Eso no lo puede dar el azar.

Lo que se prueba
================
1. Para cada byte, se busca la constante K que hace que byte + K = -paneo en
   los 261 frames, y se cuenta cuantos frames coinciden exactamente.
2. El byte ganador tiene que dar 261/261. Cualquier byte que de 250/261 se
   descarta (seria una relacion casi lineal pero no identica).
3. Tambien se prueban los pares de 16 bits en los DOS endianismos, porque un
   valor de 16 bits con el byte alto en $00A1 daria un numero con sentido y con
   el byte alto en $00A2 daria otro distinto.
4. Y se mira si el byte se mueve a saltos de 1 (un pixel) o de mas, que es lo
   que haria una camara que avanza frame a frame.
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE = Path(r'R:\Documents\Mesen2\LuaScriptData\ambos')
X_CENTRO, Y_FAR_CENTRADO = 127.5, 48.0
DIRS: list[int] = []


def leer_dirs(lua: Path):
    dentro = False
    for linea in lua.read_text(encoding='utf-8', errors='replace').splitlines():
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


def medir():
    out = {}
    for p in sorted(BASE.glob('f*.png')):
        if not p.stem[1:].isdigit():
            continue
        img = np.asarray(Image.open(p).convert('RGB'))
        H, W = img.shape[:2]
        blanco = np.all(img >= 250, axis=2)
        filas = [y for y in range(H) if blanco[y].sum() > W * 0.45]
        if len(filas) < 3:
            continue
        g = []
        for y in filas:
            if g and y - g[-1][1] <= 2:
                g[-1][1] = y
            else:
                g.append([y, y])
        if not (154 <= g[-1][0] - g[0][0] <= 162):
            continue
        iz, de = [], []
        for y in range(int(H * 0.55), int(H * 0.85), 3):
            xs = np.nonzero(blanco[y])[0]
            xs = xs[(xs > 4) & (xs < W - 5)]
            if len(xs) >= 2:
                iz.append(int(xs.min()))
                de.append(int(xs.max()))
        if len(iz) < 4:
            continue
        sep = np.median(de) - np.median(iz) + 1
        if not (205 <= sep <= 232):
            continue
        cen = (np.median(iz) + np.median(de)) / 2
        out[int(p.stem[1:])] = (cen - X_CENTRO, g[0][0] - Y_FAR_CENTRADO)
    return out


def r(a, b) -> float:
    if a.std() < 1e-9 or b.std() < 1e-9:
        return float('nan')
    return float(np.corrcoef(a, b)[0, 1])


def main():
    leer_dirs(Path(r'C:\Users\gab3\AppData\Local\Mesen2\Scripts\ambos.lua'))
    pan = medir()
    filas, frs = [], []
    for linea in (BASE / 'mem.txt').read_text(
            encoding='utf-8', errors='replace').splitlines():
        if linea.startswith('#') or not linea.strip():
            continue
        q = linea.split()
        if len(q) < 3:
            continue
        frs.append(int(q[0]))
        filas.append([int(x) for x in q[1:]])
    M = np.array(filas, dtype=float)
    comunes = [f for f in frs if f in pan]
    idx = [frs.index(f) for f in comunes]
    M = M[idx]
    DX = np.array([pan[f][0] for f in comunes])
    DY = np.array([pan[f][1] for f in comunes])
    print(f'frames: {len(comunes)}   paneo x {DX.min():+.0f}..{DX.max():+.0f}  '
          f'y {DY.min():+.0f}..{DY.max():+.0f}')

    print()
    print('=' * 78)
    print('1. EXACTITUD: byte + K = -paneo. ¿Cuantos frames cuadran de 261?')
    print('=' * 78)
    print()
    for nom, obj in (('paneo lateral', DX), ('paneo vertical', DY)):
        print(f'  {nom}')
        res = []
        for j, d in enumerate(DIRS):
            b = M[:, j]
            K = b[0] + obj[0]              # K para que el primer frame cuadre
            aciertos = int(np.sum(b + K == -obj))
            res.append((aciertos, r(b, -obj), j, d, K))
        res.sort(reverse=True)
        for ac, rr, j, d, K in res[:6]:
            marca = '  <<< EXACTO' if ac == len(comunes) else ''
            print(f'    ${d:04X}   {ac}/{len(comunes)} cuadran   '
                  f'r={rr:+.4f}   K={K:+.0f}{marca}')
        print()

    print('=' * 78)
    print('2. ¿QUE VALORES TIENEN LOS CANDIDATOS, frame a frame?')
    print('=' * 78)
    print()
    print('   $00A2 y $00AE. Se imprime solo cuando el valor cambia, con el')
    print('   paneo medido al lado, para ver si van a la par.')
    print()
    for d in (0x00A2, 0x00AE, 0x00A6):
        if d not in DIRS:
            continue
        j = DIRS.index(d)
        b = M[:, j].astype(int)
        print(f'  --- ${d:04X}: valores {b.min()}..{b.max()}, '
              f'{len(set(b.tolist()))} distintos ---')
        print(f'  {"f":>6}{"$" + format(d, "04X"):>8}{"x med":>8}{"y med":>8}')
        prev = None
        for i, f in enumerate(comunes):
            if b[i] == prev:
                continue
            prev = b[i]
            print(f'  {f:>6}{b[i]:>8}{DX[i]:>8.0f}{DY[i]:>8.0f}')
        saltos = np.diff(b)
        saltos = saltos[saltos != 0]
        if len(saltos):
            print(f'    saltos: {sorted(set(saltos.tolist()))}')
        print()

    print('=' * 78)
    print('3. PARES DE 16 BITS, los DOS endianismos')
    print('=' * 78)
    print()
    res = []
    for nom, obj in (('y', DY), ('x', DX)):
        for j in range(M.shape[1] - 1):
            if DIRS[j] not in DIRS or DIRS[j + 1] not in DIRS:
                continue
            if DIRS[j + 1] != DIRS[j] + 1:
                continue
            le = M[:, j] + M[:, j + 1] * 256
            be = M[:, j] * 256 + M[:, j + 1]
            for v, etiq in ((le, 'LE'), (be, 'BE')):
                if v.std() < 1:
                    continue
                K = v[0] + obj[0]
                ac = int(np.sum(v + K == -obj))
                res.append((ac, etiq, nom, DIRS[j], DIRS[j + 1], K))
    res.sort(reverse=True)
    for ac, etiq, nom, dlo, dhi, K in res[:10]:
        print(f'  eje {nom}  ${dlo:04X}${dhi:04X} {etiq}   '
              f'{ac}/{len(comunes)} cuadran   K={K:+.0f}')
    print()

    print('=' * 78)
    print('4. DIAGNOSTICO')
    print('=' * 78)
    print()
    print('  Si algun byte da 261/261, la camara ESTA en WRAM como un valor de')
    print('  pixeles y ya se puede leer directamente del juego, no deducirla.')
    print('  Si ninguno llega, la camara se calcula al pintar a partir de la')
    print('  pelota, que es justo lo que hace sigue_pelota() en el clon.')


if __name__ == '__main__':
    main()