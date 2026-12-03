"""Encaja las constantes del empaquetador OAM (§24.2) contra la traza:
   oam_sombra = (A + ground) mod 256,  ground = y_true - 128
   oam_balón  = (A + ground - z) mod 256
y valida la regla de carry de y ($142F sin $1430)."""
import collections
import csv
from pathlib import Path

TRAZA = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_paridad_rally\traza_rally_determinista.csv")
filas = []
with TRAZA.open(newline="") as f:
    for d in csv.DictReader(f):
        filas.append({k: int(v) for k, v in d.items()})

# 1) A para la sombra usando solo frames con y_int >= 128 (carry=0, sin ambiguedad)
A_som = collections.Counter()
A_bal = collections.Counter()
for r in filas:
    if r["oam_sy"] >= 224 or r["oam_by"] >= 224:
        continue
    y_int = r["ball_y_int"]
    if y_int < 128:
        continue
    ground = y_int - 128
    z = r["ball_z_int"]
    A_som[(r["oam_sy"] - ground) % 256] += 1
    A_bal[(r["oam_by"] - (ground - z)) % 256] += 1
print("A sombra (top5):", A_som.most_common(5))
print("A balon  (top5):", A_bal.most_common(5))

# 2) con el A mejor: comprobar z = (oam_sy - oam_by) mod 256 en todos los frames
A = A_som.most_common(1)[0][0]
okz = badz = 0
for r in filas:
    if r["oam_sy"] >= 224 or r["oam_by"] >= 224:
        continue
    z_calc = (r["oam_sy"] - r["oam_by"]) % 256
    if z_calc > 127:
        z_calc -= 256
    if z_calc == r["ball_z_int"]:
        okz += 1
    else:
        badz += 1
print(f"z desde OAM (oam_sy-oam_by): {okz} ok / {badz} mal")

# 3) carry: ground = (oam_sy - A) mod 256 (signed); comparar con y_int+256*carry
ok = bad = 0
ejemplo = []
for r in filas:
    if r["oam_sy"] >= 224:
        continue
    ground = (r["oam_sy"] - A) % 256
    if ground > 223:
        ground -= 256
    y_int = r["ball_y_int"]
    y_true = ground + 128
    carry = 1 if y_int < 128 else 0
    y_regla = y_int + 256 * carry
    if y_true == y_regla:
        ok += 1
    else:
        bad += 1
        if len(ejemplo) < 10:
            ejemplo.append((r["frame"], y_int, r["oam_sy"], ground, y_true, y_regla))
print(f"carry y: {ok} ok / {bad} mal")
for e in ejemplo:
    print(f"  fr {e[0]}: y_int={e[1]} oam_sy={e[2]} ground={e[3]} y_true(OAM)={e[4]} y_regla={e[5]}")

# 4) reparto de ground en los botes (z<=1) para ver la distribucion real
botes = []
for i in range(len(filas) - 1):
    a, b = filas[i], filas[i + 1]
    if a["vz"] < 0 <= b["vz"] and b["ball_z_int"] <= 1:
        botes.append(b)
g = []
for r in botes:
    if r["oam_sy"] >= 224:
        g.append(None)
        continue
    ground = (r["oam_sy"] - A) % 256
    if ground > 223:
        ground -= 256
    g.append(ground)
vis = [x for x in g if x is not None]
print(f"\nbotes: {len(g)}  sombra visible: {len(vis)}  oculta: {len(g)-len(vis)}")
if vis:
    vis_s = sorted(vis)
    print(f"ground: min {vis_s[0]}  p25 {vis_s[len(vis)//4]}  mediana {vis_s[len(vis)//2]}  "
          f"p75 {vis_s[3*len(vis)//4]}  max {vis_s[-1]}")
    hist = collections.Counter((x // 16) * 16 for x in vis)
    for k in sorted(hist):
        print(f"  filas {k:3d}-{k+15:3d}: {hist[k]:3d}")
