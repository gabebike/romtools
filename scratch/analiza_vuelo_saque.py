import csv
from pathlib import Path

csv_path = Path(r"R:\Documents\Proyecto predeterminado\romtools\salida\traza_rally_1200.csv")

with open(csv_path, "r", encoding="utf-8") as f:
    r = csv.DictReader(f)
    rows = {int(row['frame']): row for row in r}

print("=" * 80)
print("ANALISIS DEL VUELO DEL SAQUE (Frames 2685 a 2758)")
print("=" * 80)
print(f"{'Frame':>5} | {'X (px,sub)':>13} | {'Y (px,sub)':>13} | {'Z (px,sub)':>13} | {'Vx':>5} | {'Vy':>5} | {'Vz':>5} | {'dVz':>4}")
print("-" * 80)

prev_vz = None
for f in range(2685, 2758):
    w = rows[f]
    x_px, x_sub = int(w['bx_px']), int(w['bx_sub'])
    y_px, y_sub = int(w['by_px']), int(w['by_sub'])
    z_px, z_sub = int(w['bz_px']), int(w['bz_sub'])
    vx = int(w['vx'])
    vy = int(w['vy'])
    vz = int(w['vz'])
    dvz = (vz - prev_vz) if prev_vz is not None else 0
    prev_vz = vz
    if f <= 2695 or f >= 2750 or f % 10 == 0:
        print(f"{f:>5} | {x_px:>4}px,{x_sub:>3}s | {y_px:>4}px,{y_sub:>3}s | {z_px:>4}px,{z_sub:>3}s | {vx:>5} | {vy:>5} | {vz:>5} | {dvz:>4}")
