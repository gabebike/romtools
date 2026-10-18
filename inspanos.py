# -*- coding: utf-8 -*-
"""Inspeccion cruda de salida/panos.csv: semantica de dx,dy y fuente_*."""
import csv
from collections import Counter
from pathlib import Path

rows = []
with open(Path(__file__).parent / "salida" / "panos.csv", newline="",
          encoding="utf-8") as f:
    rd = csv.reader(f)
    cab = next(rd)
    for r in rd:
        rows.append((int(r[0]), int(r[1]), int(r[2]), r[3], r[4]))

print("cab:", cab)
print("primeras 12:", rows[:12])
print("intro 1035..1055:")
for r in rows[1034:1055]:
    print("  ", r)
print("post 1221..1241:")
for r in rows[1220:1241]:
    print("  ", r)
print("fuente_dy:", Counter(r[3] for r in rows).most_common())
print("fuente_dx:", Counter(r[4] for r in rows).most_common())

post = [r for r in rows if r[0] >= 1221]
print("post dx: min %d max %d media %.2f"
      % (min(r[1] for r in post), max(r[1] for r in post),
         sum(r[1] for r in post) / len(post)))
print("post dy: min %d max %d media %.2f"
      % (min(r[2] for r in post), max(r[2] for r in post),
         sum(r[2] for r in post) / len(post)))
hdx = sorted(Counter(r[1] for r in post).items())
hdy = sorted(Counter(r[2] for r in post).items())
print("hist dx:", hdx[:16], "...", hdx[-6:])
print("hist dy:", hdy[:16], "...", hdy[-6:])
prev = [r for r in rows if r[0] <= 1034]
print("prev dx min/max:", min(r[1] for r in prev), max(r[1] for r in prev))
intro = [r for r in rows if 1035 <= r[0] <= 1219]
print("intro sumdx %d sumdy %d dx[min,max]=(%d,%d) dy[min,max]=(%d,%d)"
      % (sum(r[1] for r in intro), sum(r[2] for r in intro),
         min(r[1] for r in intro), max(r[1] for r in intro),
         min(r[2] for r in intro), max(r[2] for r in intro)))
# tramos de signo en post: como se reparten los desplazamientos laterales
neg = [r[0] for r in post if r[1] < -1]
print("frames post con dx<-1:", neg[:60], "total", len(neg))
grande = [r for r in post if abs(r[1]) > 15]
print("post |dx|>15:", grande[:40], "total", len(grande))
