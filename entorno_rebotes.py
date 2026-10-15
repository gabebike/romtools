# -*- coding: utf-8 -*-
"""entorno_rebotes.py - CUANTOS REBOTES HACE LA PELOTA Y DONDE SE PARA.

Sobre el volcado anim_jug, para CADA intervalo de presencia de la pelota
(anim.json 'puntos'), se cuentan los rebotes (maximos locales de y = toques
de suelo en pantalla) y se mira como termina:¿frenada en el suelo, salida de
pantalla o corte en vuelo?  La camara panea, asi que el "maximo local de y"
se mide contra la linea base de la sombra cuando existe; aqui se usa el
maximo local de y de la propia pelota con umbral de 2 px.

Ademas: traza completa de los intervalos con 2+ rebotes, que son los que
muestran el comportamiento "sigue hasta que frene".
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

AQUI = Path(__file__).parent
anim = json.loads((AQUI / "salida" / "anim" / "anim.json")
                  .read_text(encoding="utf-8"))
pel = {f: (x, y) for f, x, y in anim["pelota"]}

print("intervalo      dur  rebotes  final")
rebotes_multi = []
for f0, f1 in anim["puntos"]:
    fs = [f for f in range(f0, f1 + 1) if f in pel]
    if len(fs) < 8:
        continue
    ys = np.array([pel[f][1] for f in fs])
    xs = np.array([pel[f][0] for f in fs])
    # rebotes: maximos locales de y (suelo = y grande) con valle de >=3 px
    n_reb = 0
    reb_f = []
    for i in range(2, len(ys) - 2):
        if ys[i] >= ys[i - 1] and ys[i] >= ys[i + 1] and \
                ys[i] - max(ys[max(0, i - 6):i].min(),
                            ys[i + 1:i + 7].min()) >= 3:
            # evitar doble conteo pegado al anterior
            if not reb_f or fs[i] - reb_f[-1] > 4:
                n_reb += 1
                reb_f.append(fs[i])
    v = np.hypot(xs[-1] - xs[-4], ys[-1] - ys[-4]) / max(1, fs[-1] - fs[-4])
    fin = ("frenada" if v < 0.8 else
           "sale" if (xs[-1] < 8 or xs[-1] > 248 or ys[-1] < 8 or
                      ys[-1] > 216) else "corte")
    print("%5d..%5d %4d     %d     %-8s v_ult=%.1f  rebotes_en=%s" %
          (f0, f1, f1 - f0 + 1, n_reb, fin, v, ",".join(map(str, reb_f))))
    if n_reb >= 2:
        rebotes_multi.append((f0, f1, reb_f, fin))

print("\n=== trazas de los intervalos con 2+ rebotes ===")
for f0, f1, reb_f, fin in rebotes_multi[:6]:
    print("--- %d..%d (%s) rebotes en %s ---" % (f0, f1, fin, reb_f))
    s = []
    for f in range(f0, f1 + 1):
        if f in pel:
            x, y = pel[f]
            marca = "*" if f in reb_f else " "
            s.append("%d:%.0f,%.0f%s" % (f, x, y, marca))
    print(" ".join(s))
    print()
