"""Desenvuelve y_true (16 bits) desde y_int (byte bajo) usando:
  1. continuidad: |y_true[t+1] - y_true[t]| <= 16 px (nunca salta)
  2. anclaje: sombra OAM visible (oam_sy < 224) => sprite y = y_true - 128
     en [0,223] => y_true en [128, 351]
  3. resets de punto: salto > 16 px => nueva tirada (re-anclar)

Despues clasifica los botes por fila de suelo = y_true - 128:
  IN si fila en [47, 205] (fondo lejano / fondo cercano, camera.py)
"""
import csv
from pathlib import Path

TRAZA = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_paridad_rally\traza_rally_determinista.csv")
MAX_PASO = 16
A6 = 128  # paneo vertical (§24.1 ejemplo: $A6 = $80)

filas = []
with TRAZA.open(newline="") as f:
    for d in csv.DictReader(f):
        filas.append({k: int(v) for k, v in d.items()})

n = len(filas)
y_true = [None] * n
anclados = 0


def candidatos(y_int, visible):
    c = []
    for k in (-1, 0, 1, 2, 3):
        v = y_int + 256 * k
        if visible and not (A6 <= v <= A6 + 223):
            continue
        if not visible and (A6 <= v <= A6 + 223):
            # sombra oculta: el sprite NO puede estar en pantalla
            continue
        if -256 <= v <= 1024:
            c.append(v)
    return c


# arranque: primer frame con sombra visible
ini = next((i for i, r in enumerate(filas) if r["oam_sy"] < 224), None)
vis0 = filas[ini]["oam_sy"] < 224
c0 = candidatos(filas[ini]["ball_y_int"], True)
# elegir el que mejor cuadra con oam: oam = (y_true + 123) mod 256
c0.sort(key=lambda v: abs(((v + 123) % 256) - filas[ini]["oam_sy"]))
y_true[ini] = c0[0]
anclados += 1

# propagar hacia delante
for t in range(ini + 1, n):
    prev = y_true[t - 1]
    y_int = filas[t]["ball_y_int"]
    vis = filas[t]["oam_sy"] < 224
    cands = candidatos(y_int, vis)
    if not cands:
        cands = [y_int + 256 * k for k in (-1, 0, 1, 2, 3) if -256 <= y_int + 256 * k <= 1024]
    cands.sort(key=lambda v: abs(v - prev))
    elegido = cands[0]
    if abs(elegido - prev) > MAX_PASO:
        # reset de punto: re-anclar con el OAM si es visible
        if vis:
            cc = candidatos(y_int, True)
            cc.sort(key=lambda v: abs(((v + 123) % 256) - filas[t]["oam_sy"]))
            elegido = cc[0] if cc else elegido
        # si no visible, mantener el mas cercano (mejor esfuerzo)
    y_true[t] = elegido
    if vis:
        anclados += 1

# propagar hacia atras desde el primer anclado
for t in range(ini - 1, -1, -1):
    sig = y_true[t + 1]
    y_int = filas[t]["ball_y_int"]
    vis = filas[t]["oam_sy"] < 224
    cands = candidatos(y_int, vis)
    if not cands:
        cands = [y_int + 256 * k for k in (-1, 0, 1, 2, 3) if -256 <= y_int + 256 * k <= 1024]
    cands.sort(key=lambda v: abs(v - sig))
    y_true[t] = cands[0]

# coherencia OAM en visibles: oam == (y_true + 123) mod 256 (+-2 por el lag)
coinc = dist2 = otros = 0
for t, r in enumerate(filas):
    if r["oam_sy"] >= 224 or y_true[t] is None:
        continue
    esp = (y_true[t] + 123) % 256
    d = abs(esp - r["oam_sy"])
    if d <= 2:
        coinc += 1
    elif d <= 6:
        dist2 += 1
    else:
        otros += 1
print(f"anclajes visibles: {anclados}  coherencia OAM (<=2px): {coinc}  "
      f"3-6px: {dist2}  >6px: {otros}")

# clasificacion de botes
print("\nbotes: fr  y_int  y_true  fila_suelo  IN/OUT  oam_sy")
botes = []
for i in range(n - 1):
    a, b = filas[i], filas[i + 1]
    if a["vz"] < 0 <= b["vz"] and b["ball_z_int"] <= 1:
        t = i + 1
        yt = y_true[t]
        if yt is None:
            continue
        fila = yt - A6
        dentro = 47 <= fila <= 205
        botes.append((b["frame"], b["ball_y_int"], yt, fila, dentro, b["oam_sy"]))
dent = [x for x in botes if x[4]]
fuera = [x for x in botes if not x[4]]
print(f"total {len(botes)}  IN {len(dent)}  OUT {len(fuera)}  "
      f"({100*len(fuera)/max(1,len(botes)):.1f}% fuera)")
print("\nOUT por fila (lejos = <47, cerca = >205):")
for x in sorted(fuera, key=lambda v: v[3]):
    lado = "FAR" if x[3] < 47 else "NEAR"
    print(f"  fr {x[0]:>5}  y_int={x[1]:>3}  y_true={x[2]:>4}  fila={x[3]:>4}  {lado}  oam={x[5]}")
