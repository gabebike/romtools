"""
objetos.py - Los 28 registros de 4 bytes: identificar cual es la pelota.

Estructura hallada en $0540/$0580/$0640/$0680, 7 registros de 4 bytes cada uno:
    +0  X  (posicion en pantalla)
    +1  Y
    +2  algo que cambia poco
    +3  estado (40/104, 60/124, 100/126 ...)

Los cuatro grupos tienen 7 registros. La pelota sera el registro que:
  - se mueve mas rapido en X,
  - recorre mas recorrido,
  - y cambia de sentido varias veces (rebotes contra el suelo y las paredes).
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'R:\Documents\Mesen2\LuaScriptData\todo')
RE = re.compile(r'\b([0-9A-F]{5})=([0-9A-F]{2})')

GRUPOS = [0x0540, 0x0580, 0x0640, 0x0680]
POR_GRUPO = 7


def cargar():
    base = bytearray()
    for ln in (DIR / 'base.hex').read_text(errors='replace').splitlines():
        ln = ln.strip()
        if ln:
            base.extend(bytes.fromhex(ln))
    orden = []
    cambios = defaultdict(dict)
    for ln in (DIR / 'cambios.txt').read_text(errors='replace').splitlines():
        if not ln.startswith('F'):
            continue
        cab, _, resto = ln.partition(' ')
        fr = int(cab[1:])
        orden.append(fr)
        for m in RE.finditer(resto):
            cambios[fr][int(m.group(1), 16)] = int(m.group(2), 16)
    return base, orden, cambios


def main():
    base, orden, cambios = cargar()
    n = len(orden)

    dirs = set()
    for g in GRUPOS:
        for i in range(POR_GRUPO):
            for k in range(4):
                dirs.add(g + i * 4 + k)
    dirs = sorted(dirs)

    est = bytearray(base)
    b8 = {a: [] for a in dirs}
    for fr in orden:
        for a, v in cambios[fr].items():
            est[a] = v
        for a in dirs:
            b8[a].append(est[a])

    print(f'muestras: {n} (frames {orden[0]}..{orden[-1]})')
    print()

    filas = []
    for g in GRUPOS:
        for i in range(POR_GRUPO):
            a = g + i * 4
            xs = b8[a]
            ys = b8[a + 1]
            z = b8[a + 2]
            w = b8[a + 3]
            dx = [xs[j + 1] - xs[j] for j in range(n - 1)]
            dy = [ys[j + 1] - ys[j] for j in range(n - 1)]
            movx = sum(1 for v in dx if v != 0) / len(dx)
            movy = sum(1 for v in dy if v != 0) / len(dy)
            velx = sum(abs(v) for v in dx) / len(dx)
            vely = sum(abs(v) for v in dy) / len(dy)
            # cambios de sentido en X
            rev = 0
            for j in range(1, len(dx)):
                if dx[j - 1] and dx[j] and (dx[j - 1] > 0) != (dx[j] > 0):
                    rev += 1
            filas.append({
                'g': g, 'i': i, 'a': a,
                'xr': (min(xs), max(xs)), 'yr': (min(ys), max(ys)),
                'movx': movx, 'movy': movy, 'velx': velx, 'vely': vely,
                'rev': rev, 'xs': xs, 'ys': ys, 'z': z, 'w': w,
            })

    print('=== los 28 registros ===')
    print(f"{'grupo':>6} {'i':>2} {'dir':>6}  {'X min..max':>13} {'Y min..max':>13} "
          f"{'movX':>5} {'movY':>5} {'velX':>6} {'velY':>6} {'revx':>5} "
          f"{'z':>10} {'w':>10}")
    for f in filas:
        print(f"${f['g']:04X} {f['i']:2d} ${f['a']:04X}  "
              f"{f['xr'][0]:6d}..{f['xr'][1]:<6d} {f['yr'][0]:6d}..{f['yr'][1]:<6d} "
              f"{f['movx']*100:4.0f}% {f['movy']*100:4.0f}% "
              f"{f['velx']:6.2f} {f['vely']:6.2f} {f['rev']:5d} "
              f"{min(f['z']):3d}..{max(f['z']):<3d} {min(f['w']):3d}..{max(f['w']):<3d}")

    # la pelota: la que mas se mueve en X
    print()
    print('=== candidatas a pelota, ordenadas por velocidad en X ===')
    filas.sort(key=lambda f: -(f['velx'] * (1 + f['rev'] / 20)))
    for f in filas[:8]:
        print(f"  ${f['a']:04X} (grupo ${f['g']:04X} #{f['i']}): "
              f"velX={f['velx']:.2f} reversos={f['rev']} "
              f"X={f['xr'][0]}..{f['xr'][1]} Y={f['yr'][0]}..{f['yr'][1]}")
        print('      X: ' + ' '.join(f'{v:3d}' for v in f['xs'][:60]))
        print('      Y: ' + ' '.join(f'{v:3d}' for v in f['ys'][:60]))

    # CSV con las 8 mejores para graficar
    out = Path(r'R:\Documents\Proyecto predeterminado\romtools\objetos.csv')
    cols = filas[:8]
    with out.open('w', encoding='utf-8') as fh:
        fh.write('frame,' + ','.join(
            f'${f["a"]:04X}.x,${f["a"]:04X}.y' for f in cols) + '\n')
        for i, fr in enumerate(orden):
            fh.write(str(fr) + ',' + ','.join(
                f'{f["xs"][i]},{f["ys"][i]}' for f in cols) + '\n')
    print(f'\nCSV en {out}')


if __name__ == '__main__':
    main()
