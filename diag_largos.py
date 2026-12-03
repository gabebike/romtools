"""Diagnostico de los 16 largos y distribucion de |vh| (FASE 2.1)."""
import csv
import math
import statistics
from pathlib import Path

F = Path(r"R:\Documents\Proyecto predeterminado\romtools\fase21_vuelos.csv")
TRAZA = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_paridad_rally\traza_rally_determinista.csv")

filas = {}
with TRAZA.open(newline="") as f:
    for d in csv.DictReader(f):
        filas[int(d["frame"])] = {k: int(v) for k, v in d.items()}

rows = list(csv.DictReader(F.open(newline="")))
print("n vuelos:", len(rows))

# |vh| por segmento desde la traza (frame del impacto H = fr_golpe+1... ojo:
# fr_golpe en el CSV es aH['frame'] = frame del impacto)
for r in rows:
    h = filas[int(r["fr_golpe"])]
    r["vh"] = math.hypot(h["vx"], h["vy"])

larg = [r for r in rows if r["largo"] == "1"]
print("largos:", len(larg))
print("fr_golpe fr_bote  t_med  hmax   V0  G1  G2 lanz aterr   vh    delta")
for r in larg:
    print(f"{r['fr_golpe']:>7} {r['fr_bote']:>7} {r['t_med']:>5} {r['hmax_px']:>6} "
          f"{r['vy0']:>4} {r['G1']:>3} {r['G2']:>3} {r['fila_lanz']:>4} "
          f"{r['fila_aterr']:>5} {r['vh']:>6.0f} {r['delta']:>7}")

ins = sorted(r["vh"] for r in rows if r["largo"] == "0")
larg_vh = sorted(r["vh"] for r in larg)
print()
print(f"|vh| IN : mediana {statistics.median(ins):.0f}  p90 {ins[int(len(ins)*0.9)]:.0f}  max {ins[-1]:.0f}")
print(f"|vh| OUT: mediana {statistics.median(larg_vh):.0f}  max {larg_vh[-1]:.0f}")
print("los 12 mas rapidos IN:", [round(x) for x in ins[-12:]])
print("los OUT:", [round(x) for x in larg_vh])

# por tipo (G1,G2): techo de |vh| entre IN vs OUT
import collections
por_tipo = collections.defaultdict(lambda: {"in": [], "out": []})
for r in rows:
    k = (int(r["G1"]), int(r["G2"]))
    por_tipo[k]["out" if r["largo"] == "1" else "in"].append(r["vh"])
print()
print("tipos donde un OUT supera el maximo de los IN (sin techo):")
for k, v in sorted(por_tipo.items()):
    if v["out"] and v["in"] and max(v["out"]) > max(v["in"]):
        print(f"  G1={k[0]} G2={k[1]}: out max {max(v['out']):.0f} > in max {max(v['in']):.0f}")
