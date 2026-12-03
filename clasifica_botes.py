"""Clasifica los 962 botes de traza3 como IN / FONDO / LATERAL usando la rejilla
del ROM ($7E9000) como autoridad de terreno.

Reglas derivadas del desensamblado ($01:98A7 -> $7E9000, $01:96C3 -> cmp #$00F8):
  - celda 0   -> superficie de cancha  => IN
  - cualquier otro valor -> fuera de cancha
  - y16 < 168  (fila < 21)  -> mas alla del fondo lejano   => FONDO
  - y16 >= 344 (fila > 42)  -> mas alla del fondo cercano  => FONDO
  - y16/x16 >= 512          -> fuera del mapa ($D4=$11)
  - resto, valor != 0       -> lateral de cancha           => LATERAL

Ademas analiza el intervalo entre botes para detectar botes posteriores al punto
(la pelota muerta sigue rebotando) que inflarian la tasa de OUT.
"""
from pathlib import Path

REJ = Path(r"R:\Documents\Mesen2\LuaScriptData\vuelca_rejilla\rejilla.bin").read_bytes()[:4096]
TRAZA = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin").read_bytes()
REG = 1092

FONDO_LEJANO = 21 * 8   # 168: primera fila de cancha
FONDO_CERCANO = 43 * 8  # 344: primera fila despues de la cancha

botes = []
n = len(TRAZA) // REG
for i in range(n):
    off = i * REG
    frame = int.from_bytes(TRAZA[off:off + 4], "little")
    w = off + 4
    x16 = TRAZA[w + (0x142B - 0x1000)] | (TRAZA[w + (0x142C - 0x1000)] << 8)
    y16 = TRAZA[w + (0x142F - 0x1000)] | (TRAZA[w + (0x1430 - 0x1000)] << 8)
    botes.append((frame, x16, y16))


def clasifica(x16, y16):
    # La rejilla $7E9000 es la autoridad de terreno; la franja x [104,408] de
    # $9775 es solo el pre-chequeo de esa rutina, NO decide IN/OUT.
    if y16 >= 512:
        return "FONDO", "y>=512 (fuera de mapa)"
    if x16 >= 512:
        return "LATERAL", "x>=512 (fuera de mapa)"
    v = REJ[(y16 // 8) * 64 + (x16 // 8)]
    if v == 0:
        return "IN", "celda 0 (cancha)"
    if y16 < FONDO_LEJANO:
        return "FONDO", f"celda {v}, y16<{FONDO_LEJANO} (detrás del fondo lejano)"
    if y16 >= FONDO_CERCANO:
        return "FONDO", f"celda {v}, y16>={FONDO_CERCANO} (detrás del fondo cercano)"
    return "LATERAL", f"celda {v}, y en cancha (x16={x16})"


conteo = {}
motivos = {}
for frame, x16, y16 in botes:
    c, m = clasifica(x16, y16)
    conteo[c] = conteo.get(c, 0) + 1
    motivos.setdefault(c, {})
    motivos[c][m] = motivos[c].get(m, 0) + 1

total = len(botes)
print(f"TOTAL botes: {total}\n")
for c in ("IN", "FONDO", "LATERAL"):
    k = conteo.get(c, 0)
    print(f"  {c:8s} {k:4d}  ({100 * k / total:5.1f}%)")
    for m, kk in sorted(motivos.get(c, {}).items(), key=lambda kv: -kv[1]):
        print(f"             - {m}: {kk}")

print("\n--- comparacion con nuestro Godot (30000 frames: 380 golpes) ---")
print("  nosotros: FONDO 0 (0.0%), LATERAL 39 (10.3%)")
print(f"  ROM crudo: FONDO {conteo.get('FONDO',0)} ({100*conteo.get('FONDO',0)/total:.1f}%), "
      f"LATERAL {conteo.get('LATERAL',0)} ({100*conteo.get('LATERAL',0)/total:.1f}%)")

# Intervalos entre botes (para separar botes de rally de botes post-punto)
print("\n--- intervalo entre botes consecutivos (frames) ---")
deltas = [botes[i + 1][0] - botes[i][0] for i in range(total - 1)]
deltas_s = sorted(deltas)
print(f"  min {deltas_s[0]}  p10 {deltas_s[len(deltas_s)//10]}  med {deltas_s[len(deltas_s)//2]}  "
      f"p90 {deltas_s[9*len(deltas_s)//10]}  max {deltas_s[-1]}")
import collections
hist = collections.Counter()
for d in deltas:
    if d <= 5:
        hist["<=5"] += 1
    elif d <= 15:
        hist["6-15"] += 1
    elif d <= 40:
        hist["16-40"] += 1
    elif d <= 80:
        hist["41-80"] += 1
    elif d <= 160:
        hist["81-160"] += 1
    else:
        hist[">160"] += 1
for k in ("<=5", "6-15", "16-40", "41-80", "81-160", ">160"):
    print(f"  {k:>8}: {hist[k]}")

# Tasas separando por si el bote siguiente es muy rapido (posible pelota muerta)
print("\n--- tasas si descartamos botes con siguiente bote en <=15 frames ---")
c2 = {}
t2 = 0
for i, (frame, x16, y16) in enumerate(botes):
    if i < len(botes) - 1 and deltas[i] <= 15:
        continue
    c, _ = clasifica(x16, y16)
    c2[c] = c2.get(c, 0) + 1
    t2 += 1
for c in ("IN", "FONDO", "LATERAL"):
    k = c2.get(c, 0)
    print(f"  {c:8s} {k:4d}  ({100 * k / t2:5.1f}%)  de {t2}")
