#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dibuja el perfil de energia de un wav: una barra por trozo de tiempo.

POR QUE EXISTE ESTE FICHERO
============================
spc_segmenta dice QUE suena y cuanto dura, pero no distingue un golpe de
pelota (corto y seco) de una rafaga de varios golpes seguidos, ni una fanfarria
de un tema con compas.  Con una barra por decima de segundo se ve a la vista:

    0.0s  -17 dB | ############################
    0.1s  -22 dB | ###############
    0.2s  -inf dB |

Lo que se imprime es el RMS de cada trozo en dBFS, y ademas dos cifras que
sirven para clasificar sin oir nada:

  * picos: cuantas veces el perfil sube y baja por encima de -50 dB
    (un solo pico = una explosion; varios = una secuencia, como notas o
    golpes).
  * ataque: segundos desde el principio hasta el pico mas fuerte.

USO
===
    python spc_perfil.py archivo.wav [paso_segundos] [umbral_db]
por defecto: paso 0,1 s y umbral -50 dB
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spc_segmenta import leer_mono  # noqa: E402


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    ruta = Path(sys.argv[1])
    paso = float(sys.argv[2]) if len(sys.argv) > 2 else 0.1
    umbral = float(sys.argv[3]) if len(sys.argv) > 3 else -50.0

    if not ruta.is_file():
        print(f"no existe {ruta}")
        return 1

    mono, sr = leer_mono(ruta)
    tam = max(1, int(paso * sr))

    perfiles = []
    for i in range(0, len(mono), tam):
        trozo = mono[i:i + tam]
        if not trozo:
            break
        s = sum(v * v for v in trozo) / len(trozo)
        db = 20.0 * math.log10(math.sqrt(s) / 32768.0) if s > 0 else float("-inf")
        perfiles.append(db)

    # barras: 40 = el pico, una skala de -90 dB a pico
    pico = max(p for p in perfiles if p > float("-inf")) if any(
        p > float("-inf") for p in perfiles) else -90.0
    print(f"{ruta.name}: {len(perfiles)} trozos de {paso}s, "
          f"pico {pico:.1f} dBFS, muestreo {sr} Hz, {len(mono) / sr:.1f}s")
    for n, db in enumerate(perfiles):
        if db == float("-inf"):
            barra = ""
            etiqueta = "  silencio"
        else:
            ancho = max(0, min(40, int(round((db - (pico - 90)) / 90 * 40))))
            barra = "#" * ancho
            etiqueta = f"{db:6.1f} dB"
        print(f"  {n * paso:5.1f}s {etiqueta} | {barra}")

    # picos por encima del umbral
    sonando = [db > umbral for db in perfiles]
    picos = 0
    for a, b in zip([False] + sonando, sonando + [False]):
        if b and not a:
            picos += 1
    mayor = max(range(len(perfiles)), key=lambda i: perfiles[i]
                if perfiles[i] > float("-inf") else -1e9)
    print(f"\npicos por encima de {umbral:.0f} dB: {picos}   "
          f"pico maximo a los {mayor * paso:.1f}s   "
          f"segundos sonando: {sum(1 for d in perfiles if d > -70)}/{len(perfiles)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
