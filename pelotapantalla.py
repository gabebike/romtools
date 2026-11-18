"""
pelotapantalla.py - Cruzar la imagen con la memoria para localizar la pelota.

ambos.lua guardó, para 261 frames consecutivos, una captura PNG y los valores
de las 802 direcciones activas de WRAM. Aqui:
  1. se resta cada frame del anterior y se sought el punto que se mueve mas
     (la pelota: pequena y rapida; los jugadores son grandes y lentos),
  2. se calcula el desplazamiento en pantalla de ese punto,
  3. y se busca que direccion de WRAM tiene el MISMO desplazamiento.

Ese cruce identifica la variable de la pelota sin adivinar por forma.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DIR = Path(r'R:\Documents\Mesen2\LuaScriptData\ambos')
ROMTOOLS = Path(r'R:\Documents\Proyecto predeterminado\romtools')


def leer_mem():
    """-> (frames, [direcciones], {frame: [valores]})"""
    dirs_txt = (ROMTOOLS / 'dirs_lua.txt').read_text(encoding='utf-8')
    dirs = [int(x, 16) for x in re.findall(r'0x([0-9A-F]{5})', dirs_txt)]
    filas = {}
    for ln in (DIR / 'mem.txt').read_text(errors='replace').splitlines():
        if ln.startswith('#') or not ln.strip():
            continue
        p = ln.split()
        if len(p) != 1 + len(dirs):
            continue
        filas[int(p[0])] = [int(v) for v in p[1:]]
    return sorted(filas), dirs, filas


def imagen(fr):
    p = DIR / f'f{fr}.png'
    if not p.exists():
        return None
    return np.asarray(Image.open(p).convert('RGB'), dtype=np.int16)


def main():
    frames, dirs, mem = leer_mem()
    print(f'frames con memoria: {len(frames)}  ({frames[0]}..{frames[-1]})')
    print(f'direcciones vigiladas: {len(dirs)}')

    # --- 1. detectar la pelota en la imagen
    print()
    print('=== deteccion de la pelota por diferencia de frames ===')
    movs = []          # (frame, x, y, area)
    previa = None
    previa_pos = []
    for fr in frames:
        img = imagen(fr)
        if img is None:
            continue
        if previa is None:
            previa = img
            previa_pos = []
            continue
        d = np.abs(img - previa).sum(axis=2)
        mask = d > 60
        lab, nlab = ndimage.label(mask)
        pos = []
        for i in range(1, nlab + 1):
            ys, xs = np.where(lab == i)
            if len(xs) < 2 or len(xs) > 400:
                continue
            pos.append((float(xs.mean()), float(ys.mean()), len(xs)))
        # emparejar con el frame anterior: el punto que mas se ha movido
        mejor = None
        for (x, y, a) in pos:
            for (px, py, pa, pfr) in previa_pos:
                dd = abs(x - px) + abs(y - py)
                if dd > 1 and dd < 80:
                    if mejor is None or dd > mejor[0]:
                        mejor = (dd, x, y, a, pfr)
                    break
        if mejor and mejor[0] >= 3:
            movs.append((fr, mejor[1], mejor[2], mejor[3]))
        previa_pos = [(x, y, a, fr) for (x, y, a) in pos]
        previa = img

    print(f'detections de objeto rapido: {len(movs)}')
    for m in movs[:25]:
        print(f'  f{m[0]}  ({m[1]:6.1f},{m[2]:6.1f})  area {m[3]}')

    if len(movs) < 4:
        print('  pocas detecciones; no se puede correlacionar')
        return

    # --- 2. cruzar con la memoria
    print()
    print('=== cruce con WRAM ===')
    # para cada par de frames consecutivos detectados, el delta en pantalla
    pares = []
    for i in range(len(movs) - 1):
        a, b = movs[i], movs[i + 1]
        if b[0] - a[0] != 1:
            continue
        pares.append((a[0], b[0],
                      b[1] - a[1], b[2] - a[2]))
    print(f'pares consecutivos utilizables: {len(pares)}')
    if not pares:
        return

    # para cada direccion, el delta en cada par
    puntajes = []
    for j, d in enumerate(dirs):
        coincidencias = 0
        detalles = 0
        for (fa, fb, dx, dy) in pares:
            va = mem[fa][j]
            vb = mem[fb][j]
            dvv = vb - va
            if dvv == 0:
                continue
            if abs(dvv) > 40:
                continue
            # misma magnitud y mismo signo que el movimiento en pantalla
            if abs(dvv) == abs(int(round(dx))) or abs(dvv) == abs(int(round(dy))):
                coincidencias += 1
        if coincidencias:
            puntajes.append((coincidencias, d))

    puntajes.sort(reverse=True)
    print(f'direcciones con coincidencias: {len(puntajes)}')
    print(f"{'dir':>7} {'coincidencias':>13} {'de':>4}")
    for c, d in puntajes[:20]:
        print(f'${d:05X} {c:13d} {len(pares):4d}')

    # volcar las 3 mejores con su trayectoria completa
    if puntajes:
        out = Path(r'R:\Documents\Proyecto predeterminado\romtools\cruzado.csv')
        mejores = [d for _, d in puntajes[:6]]
        with out.open('w', encoding='utf-8') as fh:
            fh.write('frame,xpant,ypant,' +
                     ','.join(f'${d:05X}' for d in mejores) + '\n')
            mv = {m[0]: (m[1], m[2]) for m in movs}
            for fr in frames:
                px, py = mv.get(fr, ('', ''))
                fh.write(f'{fr},{px:.1f},{py:.1f},' +
                         ','.join(str(mem[fr][dirs.index(d)]) for d in mejores) + '\n')
        print(f'\nCSV en {out}')


if __name__ == '__main__':
    main()
