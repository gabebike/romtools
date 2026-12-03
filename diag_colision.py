"""diag_colision.py - Diagnostico del fallo C/E de test_input2.gd.

1) Funcion contenedora de las lineas clave de match.gd (in_play / ult).
2) ¿Existe la regla de colision cuerpo-pelota en match.py (paridad)?
3) ¿Es alcanzable in_play=true + ult=-1 en juego real?
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

GD = Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\src\sim\match.gd")
PY = Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-py\src\sim\match.py")

lineas = GD.read_text(encoding="utf-8").splitlines()

# 1) funciones contenedoras
print("=== match.gd: funcion contenedora de cada linea ===")
objetivos = [132, 343, 466, 531, 831, 909, 943]
for n in objetivos:
    func = "?"
    for k in range(n - 1, max(-1, n - 60), -1):
        m = re.match(r"\s*func\s+(\w+)", lineas[k])
        if m:
            func = m.group(1)
            break
    print("  L%-5d %-34s <= func %s" % (n, lineas[n - 1].strip()[:34], func))

# 2) paridad: ¿match.py tiene la colision cuerpo?
print("\n=== match.py: ¿regla de colision cuerpo-pelota? ===")
py = PY.read_text(encoding="utf-8")
patron = re.compile(r"def\s+(\w+)")
funcs_py = patron.findall(py)
cuerpo = [f for f in funcs_py if "cuerpo" in f.lower() or "colision" in f.lower()]
print("  funciones con 'cuerpo'/'colision': %s" % (cuerpo or "NINGUNA"))
for frag in ("RADIO_CUERPO", "GOLPE_ALTURA_MIN", "recibir_golpe_cuerpo",
             "in_play"):
    n = py.count(frag)
    print("  %-22s aparece %d vez/veces en match.py" % (frag, n))
gd_txt = GD.read_text(encoding="utf-8")
print("  (mismo conteo en match.gd: %s)" %
      {f: gd_txt.count(f) for f in ("RADIO_CUERPO", "GOLPE_ALTURA_MIN",
                                    "recibir_golpe_cuerpo", "in_play")})

# 3) ¿in_play=true + ult=-1 alcanzable?  buscar donde se pone ult=-1 y
#    si en la MISMA funcion se pone in_play=false
print("\n=== match.gd: contextos de in_play y ultimo_jugador ===")
func_actual = ""
for i, ln in enumerate(lineas, 1):
    m = re.match(r"\s*func\s+(\w+)", ln)
    if m:
        func_actual = m.group(1)
    if re.search(r"\b(in_play\s*=|ultimo_jugador\s*=)", ln):
        print("  L%-5d func=%-24s %s" % (i, func_actual, ln.strip()[:60]))
