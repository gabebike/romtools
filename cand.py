"""
cand.py - Revisar TODAS las 775 direcciones que cambiaron (bola.txt),
descartando las familias conocidas, para buscar campos tipo coordenada.

Familias ya identificadas y que NO son la pelota:
  $0020-$02FF  rampa de interpolacion del fondo
  $xx06        contadores espejo (+1 por frame)
  $14xx        rampas de animacion (2a diferencia constante)
  $0000-$00FF  pagina directa
  $0100-$01FF  pila
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

RUTA = Path(r'K:\Documents\Mesen2\LuaScriptData\bola\bola.txt')

RE_DIR = re.compile(r'^\s+\$([0-9A-F]{5})\s+banco(\d+)\s+(\d+)\s*$')
RE_TRAZ = re.compile(r'^\s+\$([0-9A-F]{5})\s+(\d+)\s+(-?\d+)\s+(-?\d+)\s+(.*)$')
RE_CAB = re.compile(r'^\s+banco:dir \| (.*)$')
RE_LINE = re.compile(r'^\s*(\d+) \| (.*)$')


def cargar():
    fase1 = []          # (addr, banco, veces)
    trajectories = {}   # addr -> (distintos, lo, hi, [muestra])
    cab = []
    series = defaultdict(dict)   # frame -> {addr: valor}
    modo = None
    for ln in RUTA.read_text(errors='replace').splitlines():
        if 'RESUMEN de trayectorias' in ln:
            modo = 'resumen'
            continue
        m = RE_CAB.match(ln)
        if m:
            cab = [int(x.replace('$', ''), 16) for x in m.group(1).split()]
            modo = 'serie'
            continue
        m = RE_DIR.match(ln)
        if m and modo not in ('serie', 'resumen'):
            fase1.append((int(m.group(1), 16), int(m.group(2)), int(m.group(3))))
            continue
        m = RE_TRAZ.match(ln)
        if m and modo == 'resumen':
            trajectories[int(m.group(1), 16)] = (
                int(m.group(2)), int(m.group(3)), int(m.group(4)),
                m.group(5).split())
            continue
        m = RE_LINE.match(ln)
        if m and modo == 'serie' and cab:
            fr = int(m.group(1))
            vals = m.group(2).split()
            for i, v in enumerate(vals):
                if i < len(cab):
                    series[fr][cab[i]] = int(v)
    return fase1, trajectories, cab, series


def main():
    fase1, traj, cab, series = cargar()
    print(f'fase 1: {len(fase1)} direcciones')
    print(f'trayectorias: {len(traj)}')
    print(f'serie por frame: {len(series)} frames, {len(cab)} columnas')

    # --------- filtrar la familia de la rampa y los contadores $xx06
    def familia(a):
        if a < 0x0200:
            return 'DP/pila'
        if 0x0200 <= a < 0x0300:
            return 'rampa fondo'
        if (a & 0xFF) == 0x06 and 0x1000 <= a < 0x2000:
            return 'contador +1'
        if 0x1400 <= a < 0x1500:
            return 'rampa animacion'
        if 0x1200 <= a < 0x1400 or 0x1600 <= a < 0x1A00:
            return 'contadores bloques'
        return None

    print()
    print('=== direcciones SIN familia conocida, ordenadas por veces de cambio ===')
    print(f"{'addr':>7} {'banco':>5} {'veces':>6}  {'distintos':>9} {'min':>7} {'max':>7}  muestra")
    otras = []
    for a, banco, veces in fase1:
        fam = familia(a)
        if fam:
            continue
        t = traj.get(a)
        if t:
            otras.append((a, banco, veces, t))
    otras.sort(key=lambda r: -r[2])
    for a, banco, veces, (nd, lo, hi, pat) in otras[:45]:
        print(f'${a:05X} {banco:5d} {veces:6d}  {nd:9d} {lo:7d} {hi:7d}  '
              + ' '.join(pat[:10]))

    # --------- buscar patron "movimiento suave acotado" en la serie
    print()
    print('=== candidatas por forma: movimiento suave y acotado (<3000) ===')
    if series:
        frames = sorted(series)
        res = []
        for a in cab:
            vs = [series[f].get(a) for f in frames if a in series[f]]
            if len(vs) < len(frames) * 0.9 or len(vs) < 30:
                continue
            lo, hi = min(vs), max(vs)
            if hi - lo > 3000 or hi - lo < 20:
                continue
            d = [vs[i + 1] - vs[i] for i in range(len(vs) - 1)]
            # suavidad: los saltos no deben variar demasiado
            maxabs = max(abs(x) for x in d) if d else 0
            if maxabs == 0 or maxabs > 400:
                continue
            distintos = len(set(vs))
            res.append((a, lo, hi, distintos, maxabs, vs[:16]))
        res.sort(key=lambda r: -(r[3] / (1 + r[4])))
        for a, lo, hi, nd, maxabs, pat in res[:25]:
            print(f'  ${a:04X}  {lo:6d}..{hi:6d}  distintos={nd:5d} '
                  f'salto_max={maxabs:4d}  ' + ' '.join(str(v) for v in pat))


if __name__ == '__main__':
    main()
