"""Mira la traza cruda tras los botes 'largos' y tras los 6 IN de hueco largo
para decidir si el punto termino (captura/reset) o el rally continuo."""
import csv
from pathlib import Path

TRAZA = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_paridad_rally\traza_rally_determinista.csv")
F = Path(r"R:\Documents\Proyecto predeterminado\romtools\fase21_vuelos.csv")

filas = []
with TRAZA.open(newline="") as f:
    for d in csv.DictReader(f):
        filas.append({k: int(v) for k, v in d.items()})
por_frame = {r["frame"]: i for i, r in enumerate(filas)}

seg = list(csv.DictReader(F.open(newline="")))
larg = [r for r in seg if r["largo"] == "1"]
fn = [r for r in seg if r["largo"] == "0" and r["fr_golpe"] in
      ("5153", "5964", "7923", "11763", "13257", "13723")]


def volcar(titulo, fr_bote, n=22):
    print(f"\n=== {titulo} bote fr {fr_bote} ===")
    i = por_frame.get(int(fr_bote))
    if i is None:
        print("  frame fuera de la traza")
        return
    for j in range(max(0, i - 2), min(len(filas), i + n)):
        r = filas[j]
        marca = "<<" if r["frame"] == int(fr_bote) else ""
        print(f"  {r['frame']:>5} x={r['ball_x_int']:>3}.{r['ball_x_sub']:03} "
              f"y={r['ball_y_int']:>3}.{r['ball_y_sub']:03} z={r['ball_z_int']:>2} "
              f"v=({r['vx']:>5},{r['vy']:>5},{r['vz']:>5}) p2=({r['p2_x']},{r['p2_y']}) "
              f"anim={r['p2_anim']} {marca}")


for r in larg:
    volcar("LARGO", r["fr_bote"])
for r in fn:
    volcar("IN-huecolargo", r["fr_bote"], n=14)
