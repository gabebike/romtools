"""
paneley2.py - SOLO CUANDO LA CAMARA SE MUEVE DE VERDAD.

EL RESULTADO QUE OBLIGA A ESTE SCRIPT
=====================================
paneley.py salio con una correlacion de -0,058 entre donde esta la pelota y
cuanto se mueve la camara. Eso decia "la camara no sigue a la pelota", pero es
una conclusion que no se puede dar todavia, y por esto:

    p25 = -1    p50 = 0    p75 = +1    p95 = +2

Esos +-1 y +-2 no son movimiento de camara, son RUIDO de mi deteccion. El
borde de la pista lo mido como "la primera fila blanca", o sea un numero entero,
y una linea de 2 px de grosor detectada un frame aqui y otro alla da -2, +1, +2
sin que la camara se haya movido ni un pixel.

El movimiento de verdad es la cola: p5 = -9, p0 = -26. O sea que la camara se
mueve de verdad en el 5% de los frames, no en el 64%.

Si se promedia todo eso junto, la correlacion sale cero porque el 95% del ruido
ahoga a la senal. Este script corta el ruido y mira solo la senal.

LO QUE PREGUNTA
===============
En los frames donde la camara se mueve mas de 5 px:

    1. ¿De donde viene el movimiento? Si la pelota esta siempre en el mismo
       sitio (por ejemplo, siempre cerca del jugador de delante), entonces la
       camara responde a algo concreto y se puede replicar.
    2. ¿Hacia donde se mueve? Si el paneo es casi siempre hacia arriba y la
       pelota siempre esta abajo, entonces el mecanismo es "cuando la pelota
       viene hacia mi, la camara sube".
    3. ¿Y el lateral? Lo mismo, pero con los frames en los que la camara se
       mueve de lado.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from paneley import medir            # noqa: E402  (el mismo medidor)

CAPTURA = Path(r'R:\Documents\Mesen2\LuaScriptData\captura')
UMBRAL = 5.0        # px: a partir de aqui el movimiento es real, no ruido


def main():
    frames = sorted(int(p.stem[1:]) for p in CAPTURA.glob('f*.png')
                     if p.stem[1:].isdigit())
    print(f'Leyendo {len(frames)} capturas...')
    datos = []
    for fr in frames:
        img = np.asarray(Image.open(CAPTURA / f'f{fr}.png').convert('RGB'))
        m = medir(img)
        if m and m[3] is not None:
            datos.append((fr, *m))
    print(f'frames con pelota y medicion limpia: {len(datos)}')
    print()

    frs = np.array([d[0] for d in datos])
    dy = np.array([d[1] for d in datos])
    dx = np.array([d[2] for d in datos])
    by = np.array([d[3] for d in datos])
    bx = np.array([d[4] for d in datos])

    print('=' * 78)
    print(f'1. ¿CUANTO ES RUIDO Y CUANTO ES CAMARA? (umbral {UMBRAL:.0f} px)')
    print('=' * 78)
    print()
    for nom, pan in (('vertical', dy), ('lateral', dx)):
        mov = np.abs(pan) >= UMBRAL
        vals, cu = np.unique(np.round(pan, 0), return_counts=True)
        print(f'  paneo {nom}')
        print(f'    frames con |paneo| >= {UMBRAL:.0f} px: {mov.sum()} '
              f'({mov.mean() * 100:.1f}%)')
        print(f'    los 5 valores mas frecuentes: '
              f'{", ".join(f"{v:+.0f}px x{c}" for v, c in sorted(zip(vals, cu), key=lambda t: -t[1])[:5])}')
        print()

    print('=' * 78)
    print('2. EN LOS FRAMES DE PANEO REAL, ¿DONDE ESTA LA PELOTA?')
    print('=' * 78)
    print()
    mv = np.abs(dy) >= UMBRAL
    if mv.sum() >= 10:
        print(f'  frames con paneo vertical real: {mv.sum()}')
        print()
        print(f'   {"":22}{"min":>8}{"mediana":>10}{"max":>8}')
        print(f'   {"y de la pelota":22}{by[mv].min():>8.0f}'
              f'{np.median(by[mv]):>10.0f}{by[mv].max():>8.0f}')
        print(f'   {"paneo y":22}{dy[mv].min():>8.0f}'
              f'{np.median(dy[mv]):>10.0f}{dy[mv].max():>8.0f}')
        print(f'   {"x de la pelota":22}{bx[mv].min():>8.0f}'
              f'{np.median(bx[mv]):>10.0f}{bx[mv].max():>8.0f}')
        print()
        print('   Y en los frames SIN paneo, para comparar:')
        q = ~mv
        print(f'   {"y de la pelota":22}{by[q].min():>8.0f}'
              f'{np.median(by[q]):>10.0f}{by[q].max():>8.0f}')
        print(f'   {"x de la pelota":22}{bx[q].min():>8.0f}'
              f'{np.median(bx[q]):>10.0f}{bx[q].max():>8.0f}')
        print()
        print(f'   La pelota esta en y < 130 (lejos) en el '
              f'{(by[mv] < 130).mean() * 100:.0f}% de los frames con paneo, '
              f'y en el {(by[q] < 130).mean() * 100:.0f}% de los que no lo tienen.')
        print()
        print('   Si el paneo real fuera "la camara sigue a la pelota", la')
        print('   pelota estaria FUERA de su rango normal en los frames con')
        print('   paneo, y dentro en los que no. Si los rangos se solapan mucho,')
        print('   no la sigue.')
        print()
        # lo mismo para el lateral
        mx = np.abs(dx) >= UMBRAL
        if mx.sum() >= 10:
            print(f'  frames con paneo lateral real: {mx.sum()}')
            print(f'   {"":22}{"min":>8}{"mediana":>10}{"max":>8}')
            print(f'   {"x con paneo":22}{bx[mx].min():>8.0f}'
                  f'{np.median(bx[mx]):>10.0f}{bx[mx].max():>8.0f}')
            print(f'   {"x sin paneo":22}{bx[~mx].min():>8.0f}'
                  f'{np.median(bx[~mx]):>10.0f}{bx[~mx].max():>8.0f}')
            print()

    print('=' * 78)
    print('3. ¿QUE PASA EN EL TIEMPO? (los episodios de 10 px o mas)')
    print('=' * 78)
    print()
    for nom, pan in (('vertical', dy), ('lateral', dx)):
        mov = np.abs(pan) >= UMBRAL
        cambios = np.diff(mov.astype(int))
        ini = list(np.nonzero(cambios == 1)[0] + 1)
        fin = list(np.nonzero(cambios == -1)[0] + 1)
        if mov[0]:
            ini.insert(0, 0)
        if mov[-1]:
            fin.append(len(mov) - 1)
        dur = [b - a + 1 for a, b in zip(ini, fin)]
        print(f'  paneo {nom}: {len(dur)} episodios de mas de {UMBRAL:.0f} px')
        if dur:
            print(f'    duracion: minimo {min(dur)}, mediana '
                  f'{int(np.median(dur))}, maximo {max(dur)} frames')
            print(f'    a 60 fps: de {min(dur) / 60:.2f} a {max(dur) / 60:.2f} s')
        amp = [abs(pan[a:b + 1]).max() for a, b in zip(ini, fin)]
        if amp:
            print(f'    amplitud: minimo {min(amp):.0f}, mediana '
                  f'{np.median(amp):.0f}, maximo {max(amp):.0f} px')
        print()
    print('  Los episodios Y la direccion. Esto es lo que decide como se')
    print('  implementa:')
    print()
    mov = np.abs(dy) >= UMBRAL
    cambios = np.diff(mov.astype(int))
    ini = list(np.nonzero(cambios == 1)[0] + 1)
    fin = list(np.nonzero(cambios == -1)[0] + 1)
    print(f'  {"episodio":>10}{"frames":>10}{"paneo inicial":>15}'
          f'{"paneo final":>14}{"direccion":>13}')
    for a, b in list(zip(ini, fin))[:14]:
        if b - a < 2:
            continue
        ini_v, fin_v = dy[a], dy[b]
        dirn = 'hacia ARRIBA' if fin_v < ini_v - 0.5 else (
            'hacia ABAJO' if fin_v > ini_v + 0.5 else 'vuelve')
        print(f'  {a:>10}{b - a + 1:>10}{ini_v:>15.0f}{fin_v:>14.0f}'
              f'{dirn:>13}')


if __name__ == '__main__':
    main()