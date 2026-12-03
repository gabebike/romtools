import csv
from pathlib import Path

csv_path = Path(r"R:\Documents\Proyecto predeterminado\romtools\salida\traza_rally_1200.csv")

with open(csv_path, "r", encoding="utf-8") as f:
    r = csv.DictReader(f)
    rows = {int(row['frame']): row for row in r}

print(f"{'Frame':>5} | {'X':>5} | {'Y':>5} | {'Z (px,sub)':>13} | {'Vx':>5} | {'Vy':>5} | {'Vz':>5} | {'dVz':>4}")
prev_vz = None
for f in range(2704, 2722):
    w = rows[f]
    x_px = int(w['bx_px'])
    y_px = int(w['by_px'])
    z_px, z_sub = int(w['bz_px']), int(w['bz_sub'])
    vx = int(w['vx'])
    vy = int(w['vy'])
    vz = int(w['vz'])
    dvz = (vz - prev_vz) if prev_vz is not None else 0
    prev_vz = vz
    print(f"{f:>5} | {x_px:>5} | {y_px:>5} | {z_px:>4}px,{z_sub:>3}s | {vx:>5} | {vy:>5} | {vz:>5} | {dvz:>4}")
