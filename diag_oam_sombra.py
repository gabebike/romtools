"""Reconstruye la fila de suelo (sombra) del balon desde el OAM y valida
contra la regla de carry de y (FASE 2.1: correccion de filas).

§24.1: y_true (16 bits, $1430:$142F) es entero de pantalla;
       sprite_y = y_true - z - $A6(128);  sombra_y = y_true - 128.
§24.2: posicion final OAM = (descriptor+4) - 1 + $42  (mod 256).
"""
import csv
from pathlib import Path

ROM = Path(r"	R:\win\Smash Tennis (Europe).sfc".strip())
TRAZA = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_paridad_rally\traza_rally_determinista.csv")

data = ROM.read_bytes()
desc_bal = data[0x9FC4:0x9FD0]
desc_som = data[0x9FE2:0x9FEE]
print("desc balon  $9FC4:", " ".join(f"{b:02X}" for b in desc_bal))
print("desc sombra $9FE2:", " ".join(f"{b:02X}" for b in desc_som))
# +0 cabecera, +2 x base, +4 y base, +6 flags, +8 tile
bx_base = desc_bal[2]
by_base = desc_bal[4]
sx_base = desc_som[2]
sy_base = desc_som[4]
print(f"bases: balon x={bx_base} y={by_base} | sombra x={sx_base} y={sy_base}")

filas = []
with TRAZA.open(newline="") as f:
    for d in csv.DictReader(f):
        filas.append({k: int(v) for k, v in d.items()})

ok = bad = oculto = 0
ejemplo = []
for r in filas:
    # fila de suelo desde la sombra OAM: oam_sy = (sy_base - 1 + ground) mod 256
    oam = r["oam_sy"]
    if oam >= 224:
        oculto += 1
        continue
    ground_oam = (oam - (sy_base - 1)) % 256
    # ground en [0,223] visible; si el calculo da >223, probar -256
    if ground_oam > 223:
        ground_oam -= 256
    # regla de carry desde y_int ($142F solo): y_true = y_int + 256*carry
    y_int = r["ball_y_int"]
    z = r["ball_z_int"]
    # ground = y_true - 128 (sombra, z=0); en el bote z<=1
    # carry: y_true = y_int si y_int>=128 (carry0) o y_int+256 si <128 (carry1)
    # pero con la sombra ya tenemos ground directo; validemos y_true = ground+128
    y_true = ground_oam + 128
    carry = 1 if y_int < 128 else 0
    y_regla = y_int + 256 * carry
    # la regla solo puede fallar si y_true<128 (fuera de pantalla arriba)
    if y_true == y_regla or (y_true < 128 and y_int == y_true):
        ok += 1
    else:
        bad += 1
        if len(ejemplo) < 12:
            ejemplo.append((r["frame"], y_int, z, oam, ground_oam, y_true, y_regla))

print(f"\nframes validados: {ok}  discrepancias: {bad}  sombra oculta (>=224): {oculto}")
for e in ejemplo:
    print(f"  fr {e[0]}: y_int={e[1]} z={e[2]} oam_sy={e[3]} ground_oam={e[4]} "
          f"y_true={e[5]} y_regla={e[6]}")
