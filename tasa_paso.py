#!/usr/bin/env python3
"""Mide la tasa de EXITO de la captura del paso N de la puerta DIP.

Lanza el clon N veces con el mismo comando que puerta_dip.capturar() y
cuenta cuantas veces sale el paso pedido exacto.  Sirve para saber si la
intermitencia de la puerta ha cambiado de tasa, sin esperar a la puerta
entera (que son 11 lanzamientos).

Uso:  python tasa_paso.py [paso] [n] [proyecto]

proyecto es opcional: la ruta al clon que se lanza (por defecto el de
trabajo).  Sirve para comparar la tasa contra una copia limpia de HEAD.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import puerta_dip as pd  # noqa: E402

PASO = int(sys.argv[1]) if len(sys.argv) > 1 else 20
N = int(sys.argv[2]) if len(sys.argv) > 2 else 10
if len(sys.argv) > 3:
    pd.PROY = Path(sys.argv[3]).resolve()
print(f"proyecto: {pd.PROY}")

ok = 0
fallos: list[str] = []
for i in range(N):
    try:
        pd.capturar(PASO, ["--pista=night"])
        ok += 1
        print(f"  [{i + 1:2d}/{N}] paso {PASO}: OK", flush=True)
    except SystemExit as e:
        fallos.append(str(e).splitlines()[0])
        print(f"  [{i + 1:2d}/{N}] paso {PASO}: FALLO  {str(e).splitlines()[0]}",
              flush=True)

print()
print(f"paso {PASO}: {ok}/{N} correctos ({100.0 * ok / N:.0f} %)")
for f in fallos:
    print("  fallo: " + f)
sys.exit(0 if ok == N else 1)
