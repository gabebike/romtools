"""Cruza la clasificacion IN/OUT por filas con el comportamiento del ROM:
si tras un bote clasificado como FUERA el punto termina, el hueco hasta el
siguiente golpe es largo; si el rally continua, era IN.

hueco = fr_golpe(siguiente segmento) - fr_bote(actual)
"""
import csv
import statistics
from pathlib import Path

F = Path(r"R:\Documents\Proyecto predeterminado\romtools\fase21_vuelos.csv")
rows = list(csv.DictReader(F.open(newline="")))
for i, r in enumerate(rows):
    r["hueco"] = (int(rows[i + 1]["fr_golpe"]) - int(r["fr_bote"])) if i + 1 < len(rows) else None

ins = [r for r in rows if r["largo"] == "0" and r["hueco"] is not None]
larg = [r for r in rows if r["largo"] == "1" and r["hueco"] is not None]

hi = sorted(r["hueco"] for r in ins)
print(f"huecos IN : mediana {statistics.median(hi):.0f}  p75 {hi[int(len(hi)*.75)]}  "
      f"p90 {hi[int(len(hi)*.9)]:.0f}  max {hi[-1]}")
print()
print("largos con su hueco y fila de aterrizaje:")
for r in larg:
    print(f"  fr {r['fr_golpe']:>5}: aterr fila {r['fila_aterr']:>3}  hueco={r['hueco']:>4}")

# Los bordes (42..46) y los claros: si hueco > p90 de los IN -> punto termino (OUT)
umbral = hi[int(len(hi) * 0.9)]
print(f"\numbral hueco (p90 IN) = {umbral}")
conf_out = sum(1 for r in larg if r["hueco"] > umbral)
print(f"largos cuyo hueco sugiere punto terminado: {conf_out}/{len(larg)}")
# falsos positivos: clasificados OUT pero el rally siguio (hueco normal)
fp = [r for r in larg if r["hueco"] <= umbral]
print("clasificados OUT pero posible IN (hueco corto):")
for r in fp:
    print(f"  fr {r['fr_golpe']}: aterr {r['fila_aterr']} hueco {r['hueco']}")
# al reves: IN con hueco largo (falso negativo: el OUT no lo detecte por fila)
fn = [r for r in ins if r["hueco"] > umbral]
print(f"\nIN con hueco largo (candidatos a OUT no detectado por fila): {len(fn)}")
for r in fn:
    print(f"  fr {r['fr_golpe']}: aterr {r['fila_aterr']} lanz {r['fila_lanz']} hueco {r['hueco']}")
