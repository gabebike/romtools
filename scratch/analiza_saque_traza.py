import csv
from pathlib import Path

csv_path = Path(r"R:\Documents\Proyecto predeterminado\romtools\salida\traza_rally_1200.csv")
with open(csv_path, "r", encoding="utf-8") as f:
    r = csv.DictReader(f)
    rows = [row for row in r if 2640 <= int(row['frame']) <= 2700]

print(f"Total rows in window: {len(rows)}")
for row in rows[:50]:
    f = row['frame']
    bx = f"{row['bx_px']}.{row['bx_sub']}"
    by = f"{row['by_px']}.{row['by_sub']}"
    bz = f"{row['bz_px']}.{row['bz_sub']}"
    vx, vy, vz = row['vx'], row['vy'], row['vz']
    p1 = f"({row['p1_x']},{row['p1_y']})"
    p2 = f"({row['p2_x']},{row['p2_y']})"
    btile = hex(int(row['oam_btile'])) if row['oam_btile'] != '' else ''
    print(f"f={f:>4} bX={bx:>7} bY={by:>7} bZ={bz:>7} Vx={vx:>5} Vy={vy:>5} Vz={vz:>5} P1={p1:>11} P2={p2:>11} tile={btile}")
