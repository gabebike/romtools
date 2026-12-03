import csv
from pathlib import Path

csv_path = Path(r"R:\Documents\Proyecto predeterminado\romtools\salida\traza_rally_1200.csv")

with open(csv_path, "r", encoding="utf-8") as f:
    r = csv.DictReader(f)
    rows = {int(row['frame']): row for row in r}

# El Toss arranca en el frame 2644 y el golpe ocurre en 2685
# En frame 2644:
# z_total = (16 << 8) | 0 = 4096 subpx = 16.0 px
# vz = 896 subpx/f
# g_toss = 32 subpx/f^2

z_total = (16 << 8)
vz = 896
g_toss = 32

errores = 0
total_frames = 0

print("=" * 70)
print("TEST DE PARIDAD DETERMINISTA: DINAMICA DE TOSS (Frames 2644 a 2684)")
print("=" * 70)
print(f"{'Frame':>5} | {'Sim Z (px,sub)':>14} | {'WRAM Z (px,sub)':>15} | {'Sim Vz':>6} | {'WRAM Vz':>7} | {'Diff':>4}")
print("-" * 70)

for f in range(2644, 2685):
    total_frames += 1
    w_row = rows[f]
    w_px = int(w_row['bz_px'])
    w_sub = int(w_row['bz_sub'])
    w_z = (w_px << 8) | w_sub
    w_vz = int(w_row['vz'])
    
    sim_px = z_total >> 8
    sim_sub = z_total & 0xFF
    diff = abs(z_total - w_z) + abs(vz - w_vz)
    if diff > 0:
        errores += 1
        estado = f"ERR ({diff})"
    else:
        estado = "OK"

    if f <= 2650 or f >= 2680 or diff > 0:
        print(f"{f:>5} | {sim_px:>5}px, {sim_sub:>3}sub | {w_px:>6}px, {w_sub:>3}sub | {vz:>6} | {w_vz:>7} | {estado}")
    
    # Integrador para el siguiente frame
    # En SNES:
    # vz_siguiente = vz - 32
    # z_siguiente = z_total + vz_siguiente
    vz -= g_toss
    z_total += vz

print("-" * 70)
print(f"Total frames evaluados: {total_frames}")
print(f"Errores: {errores}")
if errores == 0:
    print("PARIDAD 100.0% BIT A BIT EN TOSS")
else:
    print("FALTA AJUSTAR ORDEN DE ACUMULADOR")
