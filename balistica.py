"""
balistica.py - Buscar la variable de la pelota en un volcado completo de WRAM.

Entrada (carpeta de datos de todo.lua):
    base.hex      snapshot inicial de los 128 KB (lineas de 32 hex)
    cambios.txt   F<frame> n=<n> <addr>=<byte> ...   (un muestreo cada 2 frames)

Reconstruye la serie de cada direccion y la puntua por "parecer una pelota":
  - presente en TODAS las muestras (un objeto vivo, no un evento puntual)
  - recorrido acotado pero amplio (una pelota recorre la pista)
  - cambia en muchos frames (se esta moviendo)
  - primera diferencia con IGUALDAD de signo durante tramos largos
    (vuelo balistico) y con cambios de signo puntuales (rebotes)

La condicion clave es la ultima: una rampa de animacion tiene 2a diferencia
constante pero NO invierte su velocidad; una pelota si, en cada rebote.
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

DIR = Path(r'R:\Documents\Mesen2\LuaScriptData\todo')

# "n=1234 AAAA=BB ..." -> solo los pares direccion=byte (el contador n= no vale)
RE_CAMB = re.compile(r'\b([0-9A-F]{5})=([0-9A-F]{2})')


def cargar_base() -> bytearray:
    b = bytearray()
    for ln in (DIR / 'base.hex').read_text(errors='replace').splitlines():
        ln = ln.strip()
        if ln:
            b.extend(bytes.fromhex(ln))
    return b


def cargar_cambios():
    """-> (frames, {addr: valor}) por muestreo"""
    base = cargar_base()
    estado = bytearray(base)
    muestras = []
    for ln in (DIR / 'cambios.txt').read_text(errors='replace').splitlines():
        if ln.startswith('#') or not ln.strip():
            continue
        cab, _, resto = ln.partition(' ')
        if not cab.startswith('F'):
            continue
        fr = int(cab[1:])
        for tok in resto.split():
            if '=' not in tok:
                continue
            a, v = tok.split('=')
            a = int(a, 16)
            v = int(v, 16)
            estado[a] = v
            muestras.append((fr, a, v))
    return base, muestras


def construir():
    """-> (frames_ordenados, {addr: [valores]}, base)"""
    base = bytearray(cargar_base())
    estado = bytearray(base)
    orden = []
    cambios_por_frame = defaultdict(dict)

    for ln in (DIR / 'cambios.txt').read_text(errors='replace').splitlines():
        if ln.startswith('#') or not ln.strip():
            continue
        cab, _, resto = ln.partition(' ')
        if not cab.startswith('F'):
            continue
        fr = int(cab[1:])
        orden.append(fr)
        for m in RE_CAMB.finditer(resto):
            a, v = int(m.group(1), 16), int(m.group(2), 16)
            cambios_por_frame[fr][a] = v
            estado[a] = v

    # reconstruir cada direccion
    series = defaultdict(dict)      # addr -> {frame: valor}
    est = bytearray(base)
    for fr in orden:
        for a, v in cambios_por_frame[fr].items():
            est[a] = v
        for a, v in enumerate(est):
            series[a][fr] = v
    return orden, series, base


def puntuar(serie):
    """serie = lista de valores por muestreo. Devuelve metricas o None."""
    n = len(serie)
    if n < 100:
        return None
    lo, hi = min(serie), max(serie)
    rango = hi - lo
    if rango < 40 or rango > 8000:
        return None

    d = [serie[i + 1] - serie[i] for i in range(n - 1)]
    cambian = sum(1 for x in d if x != 0)
    frac_cambio = cambian / len(d)
    if frac_cambio < 0.35:
        return None

    # cambios de signo de la velocidad (rebotes) excluyendo el ruido
    signos = [1 if x > 0 else (-1 if x < 0 else 0) for x in d]
    rebotes_ = 0
    for i in range(1, len(signos)):
        a, b = signos[i - 1], signos[i]
        if a != 0 and b != 0 and a != b:
            # solo cuenta si el salto antes y despues es apreciable
            if abs(d[i - 1]) > 1 and abs(d[i]) > 1:
                rebotes_ += 1
    # velocidad media por tramo de signo constante -> debe ser parecida
    tramos = []
    ini = 0
    for i in range(1, len(signos)):
        if signos[i] != signos[i - 1] and signos[i - 1] != 0:
            if i - ini > 8:
                tramos.append(sum(d[ini:i]) / (i - ini))
            ini = i
    if not tramos:
        return None
    vel_med = sum(abs(t) for t in tramos) / len(tramos)
    disp = sum(abs(t) for t in tramos) / len(tramos)
    if vel_med < 0.5:
        return None

    return {
        'n': n, 'lo': lo, 'hi': hi, 'rango': rango,
        'frac': frac_cambio, 'rebotes': rebotes_,
        'ntramos': len(tramos),
        'disp': disp, 'vel': vel_med,
        # dispersión de la velocidad entre tramos: una pelota vuela a velocidad
        # parecida; una animación cambia de velocidad continuamente
        'coh': disp / (1e-9 + (sum((abs(t) - vel_med) ** 2 for t in tramos)
                                / len(tramos)) ** 0.5),
        'serie': serie,
    }


def main():
    if not (DIR / 'cambios.txt').exists():
        print(f'no hay datos en {DIR}')
        return
    orden, series, base = construir()
    print(f'muestreos: {len(orden)}  (frames {orden[0]}..{orden[-1]})')
    print(f'direcciones con algun cambio: '
          f'{sum(1 for s in series.values() if len(s) < len(orden))}')
    print()

    res = []
    for a, s in series.items():
        vals = [s[f] for f in orden]
        m = puntuar(vals)
        if m:
            m['addr'] = a
            res.append(m)
    print(f'candidatas: {len(res)}')

    # puntuar: media velocidad * rebotes, penalizando rangos enormes
    res.sort(key=lambda m: -(m['vel'] * min(m['rebotes'], 40) / (1 + m['rango'] / 400)))

    print()
    print('=== posibles campos de la pelota ===')
    print(f"{'addr':>7} {'banco':>5} {'rango':>12} {'cambia':>7} {'rebotes':>7} "
          f"{'v media':>8} {'vmax':>6}  patron")
    for m in res[:45]:
        a = m['addr']
        s = m['serie']
        pat = ' '.join(str(s[i]) for i in range(0, min(len(s), 30), 2))
        print(f"${a:05X} {a // 0x8000:5d} {m['lo']:5d}..{m['hi']:5d} "
              f"{m['frac']*100:6.1f}% {m['rebotes']:7d} {m['vel']:8.2f} "
              f"{m['rango']:6d}  {pat}")

    # Volcar las 15 mejores a CSV para mirar la trayectoria entera
    out = Path(r'R:\Documents\Proyecto predeterminado\romtools\balistica.csv')
    with out.open('w', encoding='utf-8') as fh:
        cols = [m['addr'] for m in res[:15]]
        fh.write('frame,' + ','.join(f'${a:05X}' for a in cols) + '\n')
        for i, fr in enumerate(orden):
            fh.write(str(fr) + ',' +
                     ','.join(str(m['serie'][i]) for m in res[:15]) + '\n')
    print(f'\nseries en {out}')


if __name__ == '__main__':
    main()
