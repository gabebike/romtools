"""Diagnostico OAM en botes: tiles, oam_sy en bruto, relacion con y_int/z."""
import collections
import csv
from pathlib import Path

TRAZA = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_paridad_rally\traza_rally_determinista.csv")
filas = []
with TRAZA.open(newline="") as f:
    for d in csv.DictReader(f):
        filas.append({k: int(v) for k, v in d.items()})

tiles = collections.Counter(r["oam_btile"] for r in filas)
print("oam_btile (balon?):", dict(sorted(tiles.items())))
print("oam_sx primeros:", [r["oam_sx"] for r in filas[:10]])

# botes con sus OAM en bruto
print("\nbotes (z<=1 al rebotar): fr y_int y_sub z oam_by oam_sy")
n = 0
for i in range(len(filas) - 1):
    a, b = filas[i], filas[i + 1]
    if a["vz"] < 0 <= b["vz"] and b["ball_z_int"] <= 1:
        print(f"  {b['frame']:>5} y={b['ball_y_int']:>3}.{b['ball_y_sub']:03} "
              f"z={b['ball_z_int']} oam_by={b['oam_by']:>3} oam_sy={b['oam_sy']:>3} "
              f"by-sy={(b['oam_sy'] - b['oam_by']) % 256}")
        n += 1
        if n >= 40:
            break
