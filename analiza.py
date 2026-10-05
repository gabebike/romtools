"""
analiza.py - Analizar el volcado de WRAM de Mesen2 para encontrar la pelota.

Entrada:  K:\\Documents\\Mesen2\\LuaScriptData\\vuelco\\vuelco.txt
Formato:  F<frame> c=<cambios> w=<escrituras> | $AAAA=v $AAAA=v ...

Idea: la posicion de la pelota es una palabra de 16 bits que
  - cambia en la mayoria de los frames (se mueve),
  - tiene valores acotados (0..~1024),
  - y sus cambios son pequenos y del mismo signo durante un tramo (vuelo).
Las coords del jugador hacen lo mismo pero en rangos distintos.
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

RUTA = Path(r'K:\Documents\Mesen2\LuaScriptData\vuelco\vuelco.txt')

RE = re.compile(r'^F(\d+)\s+c=(\d+)\s+w=(\d+)\s*\|(.*)$')


def cargar(ruta: Path):
    """-> (frames, series) donde series[addr] = [(frame, valor), ...]"""
    series = defaultdict(list)
    frames = []
    pat_addr = re.compile(r'\$([0-9A-Fa-f]{4})=(-?\d+)')
    n = 0
    for linea in ruta.read_text(errors='replace').splitlines():
        m = RE.match(linea.strip())
        if not m:
            continue
        fr = int(m.group(1))
        frames.append(fr)
        for a, v in pat_addr.findall(m.group(4)):
            series[int(a, 16)].append((fr, int(v)))
        n += 1
    return frames, series, n


def main():
    if not RUTA.exists():
        print(f'no existe {RUTA}')
        return
    frames, series, nf = cargar(RUTA)
    if not frames:
        print('sin lineas de datos')
        return

    print(f'lineas con datos : {nf}')
    print(f'frames           : {frames[0]} .. {frames[-1]}  ({len(frames)} frames)')
    print(f'direcciones      : {len(series)}')
    print()

    total = len(frames)
    print('=== candidatas: cambian en >60% de los frames y estan acotadas ===')
    print(f"{'addr':>7} {'pres':>5} {'cambia':>6} {'min':>7} {'max':>7} "
          f"{'paso medio':>10} {'muestra de valores'}")
    filas = []
    for addr, serie in series.items():
        pres = len(serie)
        if pres < total * 0.6:
            continue
        vals = [v for _, v in serie]
        lo, hi = min(vals), max(vals)
        if hi - lo > 4000:
            continue
        # paso medio entre valores consecutivos del mismo frame (interpolado)
        pasos = [abs(serie[i + 1][1] - serie[i][1]) for i in range(len(serie) - 1)]
        pm = sum(pasos) / len(pasos) if pasos else 0
        filas.append((addr, pres, pres / total, lo, hi, pm, serie))

    filas.sort(key=lambda t: -t[2])
    for addr, pres, frac, lo, hi, pm, serie in filas[:30]:
        vals = ', '.join(str(v) for _, v in serie[:14])
        print(f"${addr:04X} {pres:5d} {frac*100:5.1f}% {lo:7d} {hi:7d} "
              f"{pm:10.2f}  {vals}")

    print()
    print('=== direcciones MAS escritas por la CPU (top 25) ===')
    # las writes van aparte; uso la columna w solo como referencia global.
    # Para el ranking real leo el bloque final de "resumen" si existiera.
    print('  (ver vuelco.txt: columna w = total de escrituras acumuladas)')

    # Volcar las 12 mejores candidatas a CSV para poder graficarlas
    out = Path(r'K:\Documents\Proyecto predeterminado\romtools\series.csv')
    with out.open('w', encoding='utf-8') as fh:
        fh.write('frame,' + ','.join(f'${a:04X}' for a, *_ in filas[:12]) + '\n')
        por_frame = defaultdict(dict)
        for addr, *_ , serie in filas[:12]:
            for fr, v in serie:
                por_frame[fr][addr] = v
        for fr in sorted(por_frame):
            fh.write(str(fr) + ',' +
                     ','.join(str(por_frame[fr].get(a, '')) for a, *_ in filas[:12]) + '\n')
    print(f'\nseries escritas en {out}')


if __name__ == '__main__':
    main()
