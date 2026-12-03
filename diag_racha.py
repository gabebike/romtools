"""Racha cruda alrededor de un bote con sombra visible (fr 3305)."""
import csv
from pathlib import Path

TRAZA = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_paridad_rally\traza_rally_determinista.csv")
filas = []
with TRAZA.open(newline="") as f:
    for d in csv.DictReader(f):
        filas.append({k: int(v) for k, v in d.items()})

print("fr    y_int y_sub   z  vz    oam_by oam_sy  by  tile")
for r in filas:
    if 3280 <= r["frame"] <= 3420:
        print(f"{r['frame']:>5} {r['ball_y_int']:>5} {r['ball_y_sub']:>5} "
              f"{r['ball_z_int']:>3} {r['vz']:>5}  {r['oam_by']:>5} {r['oam_sy']:>5} "
              f"{(r['oam_sy']-r['oam_by'])%256:>4} {r['oam_btile']:>4}")
