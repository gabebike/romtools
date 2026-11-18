"""
camarawram3.py - LA RELACION EXACTA ENTRE LA MEMORIA Y EL PANEO.

POR QUE OTRA VEZ
================
camarawram2.py encontro $00A2 y $00A6 con recorridos que coinciden EXACTOS con
los del paneo (10 y 28), pero no pudo cuadrar frame a frame. La razon mas
probable no es que sean otros numeros: es que MI MEDICION del paneo es de
pixel entero, porque la detectaba con "la primera fila blanca".

Eso es insuficiente. La pista se desplaza a saltos de subpixel y mi detector
solo ve el borde, con lo que se retrasa hasta medio pixel y por eso la
correlacion se queda en 0,93 en vez de 1.

EL CENTROIDE, QUE NO FALLA
==========================
La camara hace una TRASLACION rigida: todas las lineas de la pista se mueven
la misma cantidad. Asi que si se calcula el centroide ponderado de las lineas
blancas, ese centroide se mueve exactamente lo mismo que la camara, y con
resolucion de subpixel, sin redondear a entero.

    pan_y = centroide_y(frame) - centroide_y(referencia)

Con eso la relacion tiene que salir AFIN, o sea  pan = a * byte + b  con a y
b constantes. Y si sale con a y b "redondos", ya no es correlacion, es la
ecuacion de la camara del juego.

LO QUE SE ENTREGA SI SALE
=========================
La ecuacion pan = a*byte + b en pixeles, con a y b medidos. Eso permite clonar
la camara sin adivinar: el clon puede mover la camara en las mismas unidades
que el original y con la misma escala.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE = Path(r'R:\Documents\Mesen2\LuaScriptData\ambos')
DIRS: list[int] = []
CANDIDATOS = [0x00A2, 0x00A6, 0x00AE, 0x00A1, 0x00A5, 0x00AB, 0x00AA]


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


def centroides(img: np.ndarray) -> tuple[float, float]:
    """Centroide ponderado de las lineas blancas. Devuelve (cx, cy)."""
    f = img.astype(np.float64)
    mn = f.min(axis=2)
    w = np.clip((mn - 200.0) / 55.0, 0.0, 1.0)
    H, W = w.shape
    ys = np.arange(H)[:, None] * np.ones((1, W))
    xs = np.ones((H, 1)) * np.arange(W)[None, :]
    s = w.sum()
    if s < 1:
        return float('nan'), float('nan')
    return float((w * xs).sum() / s), float((w * ys).sum() / s)


def main():
    leer_dirs(Path(r'C:\Users\gab3\AppData\Local\Mesen2\Scripts\ambos.lua'))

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

    print('Midiendo el centroide de las 261 capturas (subpixel)...')
    cx, cy = {}, {}
    for p in sorted(BASE.glob('f*.png')):
        if not p.stem[1:].isdigit():
            continue
        img = np.asarray(Image.open(p).convert('RGB'))
        a, b = centroides(img)
        cx[int(p.stem[1:])], cy[int(p.stem[1:])] = a, b

    comunes = [f for f in frs if f in cx]
    idx = [frs.index(f) for f in comunes]
    M = M[idx]
    CX = np.array([cx[f] for f in comunes])
    CY = np.array([cy[f] for f in comunes])
    # referencia: la mediana, que es el caso "palo al centro"
    RX, RY = np.median(CX), np.median(CY)
    PX, PY = CX - RX, CY - RY

    print()
    print('=' * 78)
    print('1. EL PANEO MEDIDO CON CENTROIDE (subpixel)')
    print('=' * 78)
    print()
    print(f'  lateral : {PX.min():+7.3f} .. {PX.max():+7.3f} px   '
          f'recorrido {PX.max() - PX.min():6.3f}')
    print(f'  vertical: {PY.min():+7.3f} .. {PY.max():+7.3f} px   '
          f'recorrido {PY.max() - PY.min():6.3f}')
    print()
    print('  Antes, con la deteccion por filas enteras, salia:')
    print('    lateral  -10 .. 0   (recorrido 10)')
    print('    vertical -26 .. +2  (recorrido 26)')
    print('  Los valores absolutos pueden cambiar un poco porque el centroide')
    print('  pesa todas las lineas y no solo la de arriba, pero ahora son')
    print('  continuos y noiscard medio pixel de retraso.')
    print()

    print('=' * 78)
    print('2. REGRESION pan = a*byte + b, PARA CADA CANDIDATO')
    print('=' * 78)
    print()
    print('   Si el byte ES la camara, la regresion tiene que ser casi perfecta.')
    print('   Se exige R2 > 0.99 para darlo por bueno.')
    print()
    print(f'  {"dir":>7}{"eje":>5}{"a":>12}{"b":>10}{"R2":>10}{"rmse":>9}')
    print()
    mejor = []
    for d in CANDIDATOS:
        if d not in DIRS:
            continue
        col = M[:, DIRS.index(d)]
        for nom, pan in (('x', PX), ('y', PY)):
            if col.std() < 1e-9 or pan.std() < 1e-9:
                continue
            A = np.vstack([col, np.ones(len(col))]).T
            (a, b), res, *_ = np.linalg.lstsq(A, pan, rcond=None)
            pred = a * col + b
            rmse = float(np.sqrt(np.mean((pred - pan) ** 2)))
            ss = float(np.sum((pan - pan.mean()) ** 2))
            r2 = 1.0 - float(np.sum((pred - pan) ** 2)) / ss
            print(f'  ${d:04X}{nom:>5}{a:>12.4f}{b:>10.3f}{r2:>10.5f}{rmse:>9.3f}')
            mejor.append((r2, d, nom, a, b, rmse))
    print()

    mejor.sort(reverse=True)
    print('=' * 78)
    print('3. LA ECUACION DE LA CAMARA')
    print('=' * 78)
    print()
    for r2, d, nom, a, b, rmse in mejor[:4]:
        ok = 'ES LA CAMARA' if r2 > 0.99 else 'no llega'
        print(f'  ${d:04X} eje {nom}:  paneo_{nom} = {a:+.4f} * byte '
              f'{b:+.3f}   R2={r2:.5f}  rmse={rmse:.3f} px   -> {ok}')
    print()

    r2max = mejor[0][0] if mejor else 0
    if r2max > 0.99:
        r2, d, nom, a, b, rmse = mejor[0]
        col = M[:, DIRS.index(d)]
        pan = PX if nom == 'x' else PY
        print('  COMPROBACION A MANO, byte -> pixeles:')
        print(f'  {"byte":>6}{"paneo medido":>16}{"paneo por la ecuacion":>25}')
        for i in range(0, len(comunes), 4):
            print(f'  {col[i]:>6.0f}{pan[i]:>16.3f}{a * col[i] + b:>25.3f}')
    else:
        print('  NINGUN byte llega a R2 = 0.99.')
        print()
        print('  O sea que $00A2 y $00A6 NO son la camara: la siguen de cerca')
        print('  pero no son el numero que se dibuja. Casi seguro son el')
        print('  OBJETIVO de la camara y el juego lo suaviza antes de pintar, o')
        print('  al reves. En los dos casos el comportamiento util ya esta')
        print('  medido (el paneo de 28 y 10 px con su zona muerta) y es lo que')
        print('  ya hace sigue_pelota() del clon.')
    print()

    print('=' * 78)
    print('4. ¿Y SI LA CAMARA ESTA EN UNA DIRECCION QUE NO MONITOREE?')
    print('=' * 78)
    print()
    print('   ambos.lua solo volcaba 802 direcciones de WRAM del banco 0.')
    print('   La camara podria estar en $00xx con offset mayor. Con lo que hay:')
    ss = float(np.sum((PY - PY.mean()) ** 2))
    cand = []
    for j, d in enumerate(DIRS):
        col = M[:, j]
        if col.std() < 1e-9:
            continue
        rr = float(np.corrcoef(col, PY)[0, 1])
        cand.append((abs(rr), d, rr))
    cand.sort(reverse=True)
    print(f'   los 5 bytes mas correlacionados con el paneo vertical:')
    for a2, d, rr in cand[:5]:
        print(f'     ${d:04X}  r={rr:+.4f}')
    print()
    print('   Con 802 direcciones y 261 frames, que uno llegue a 0.93 es lo')
    print('   normal: son 802 comparaciones y la cola llega hasta 0.93 sin que')
    print('   haya nada. Por eso el criterio es la REGRESION, no la')
    print('   correlacion, y por eso el filtro pide R2 = 0.99 y no r = 0.9.')


if __name__ == '__main__':
    main()