"""Clasificacion IN/OUT del ROM por TIRO, con detector de golpe corregido.

Correcciones respecto a la version anterior:
  1. PARED TRASERA: reflexion en y16 ~= 110 con vy -> -vy/2 exacto
     (vz continuo) NO es golpe. Se filtra por zona y16 103..117.
  2. SAQUE: golpe desde vy ~ 0 (a==0) si antes no habia senal; se detecta
     cambio |vy| grande con vy_previa ~ 0. Se explorara la sensibilidad.

Un bote es VIVO si entre el bote anterior y el hubo al menos un golpe
real: es el aterrizaje del tiro. Regla IN/OUT por rejilla $7E9000.
"""
from pathlib import Path
import struct
import collections

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
T3 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin")
REJ = Path(r"R:\Documents\Mesen2\LuaScriptData\vuelca_rejilla\rejilla.bin").read_bytes()[:4096]
REC2, REC3 = 1093, 1092
FL, FC = 168, 344
PARED_Y0, PARED_Y1 = 103, 120   # zona de reflexion de la pared trasera
UMBRAL_VY = 4

# hit = volteo de vy con |vy|>=4, fuera de la zona de pared;
#      o arranque desde reposo (|vy_prev|<=REPOSO) con |vy_nueva|>=ARRANQUE
REPOSO = 60
ARRANQUE = 400


def es_pared(a, b, y16):
    """Reflexion de la pared trasera: vy -> -vy/2 exacto (y16 109..118;
    combinado con bote simultaneo da ratio ~0.405)."""
    if not PARED_Y0 <= y16 <= PARED_Y1:
        return False
    if (a < 0) == (b < 0):
        return False
    r = abs(b) / abs(a) if a else 9.9
    return 0.33 <= r <= 0.55


def clasifica(x16, y16):
    if y16 >= 512:
        return "FONDO"
    if x16 >= 512:
        return "LATERAL"
    if REJ[(y16 // 8) * 64 + (x16 // 8)] == 0:
        return "IN"
    if y16 < FL or y16 >= FC:
        return "FONDO"
    return "LATERAL"


def s16(b, o):
    v = b[o] | (b[o + 1] << 8)
    return v - 65536 if v & 0x8000 else v


d2 = T2.read_bytes()
n2 = len(d2) // REC2
vy = [0] * n2
y16s = [0] * n2
for i in range(n2):
    w = i * REC2 + 4
    vy[i] = s16(d2, w + 0x422)
    y16s[i] = d2[w + 0x42F] | (d2[w + 0x430] << 8)

golpes = []
rechazados_pared = 0
arranques = 0
for i in range(1, n2):
    a, b = vy[i - 1], vy[i]
    if a != 0 and b != 0 and (a < 0) != (b < 0):
        if abs(a) + abs(b) < UMBRAL_VY:
            continue
        if es_pared(a, b, y16s[i]):
            rechazados_pared += 1
            continue
        golpes.append(i)
    elif abs(a) <= REPOSO and abs(b) >= ARRANQUE:
        # posible golpe desde reposo (saque); la pared casi nunca aplica
        if es_pared(a, b, y16s[i]):
            rechazados_pared += 1
            continue
        golpes.append(i)
        arranques += 1

print(f"golpes reales: {len(golpes)}  (volteos descartados por pared: "
      f"{rechazados_pared}; arranques desde reposo: {arranques})")

d3 = T3.read_bytes()
n3 = len(d3) // REC3
idx2 = {struct.unpack_from("<I", d2, i * REC2)[0]: i for i in range(n2)}
botes = []
for i in range(n3):
    off = i * REC3
    fr = struct.unpack_from("<I", d3, off)[0]
    w = off + 4
    x16 = d3[w + (0x142B - 0x1000)] | (d3[w + (0x142C - 0x1000)] << 8)
    y16 = d3[w + (0x142F - 0x1000)] | (d3[w + (0x1430 - 0x1000)] << 8)
    botes.append((idx2[fr], fr, x16, y16))

setg = set(golpes)
vivos = []
gaps = []
for k, (idx, fr, x, y) in enumerate(botes):
    previo = botes[k - 1][0] if k > 0 else -1
    anteriores = [g for g in golpes if previo < g <= idx]
    vivos.append(bool(anteriores))
    gaps.append(idx - anteriores[-1] if anteriores else None)

nv = sum(vivos)
print(f"botes VIVOS: {nv}; MUERTOS: {len(vivos) - nv}")


def tasas(sel, etiqueta):
    c = collections.Counter(clasifica(x, y) for (i, fr, x, y), v in zip(botes, sel) if v)
    t = sum(c.values())
    print(f"\n--- {etiqueta} (n={t}) ---")
    for k in ("IN", "FONDO", "LATERAL"):
        print(f"  {k:8s} {c.get(k,0):4d}  ({100*c.get(k,0)/t if t else 0:5.1f}%)")


tasas(vivos, "BOTES VIVOS = aterrizajes de tiro")
tasas([not v for v in vivos], "BOTES MUERTOS (post-punto / dobles)")

# gaps por clase entre vivos
porclase = collections.defaultdict(list)
for (i, fr, x, y), v, g in zip(botes, vivos, gaps):
    if v:
        porclase[clasifica(x, y)].append(g)
print("\ngap golpe->bote (vivos) por clase:")
for c, gs in porclase.items():
    gs.sort()
    print(f"  {c:8s} n={len(gs):3d}  min {gs[0]:3d} med {gs[len(gs)//2]:3d} "
          f"p90 {gs[9*len(gs)//10]:3d} max {gs[-1]:4d}")

# vivos FONDO: los verdaderos outs largos
print("\nVIVOS FONDO (outs largos reales):")
for (i, fr, x, y), v, g in zip(botes, vivos, gaps):
    if v and clasifica(x, y) == "FONDO":
        print(f"  frame {fr:6d}  x16 {x:4d} y16 {y:4d}  gap {g:3d}")

print("\n=== COMPARACION ===")
print("  Godot (380 golpes): FONDO 0 (0.0%), LATERAL 39 (10.3%)")
c = collections.Counter(clasifica(x, y) for (i, fr, x, y), v in zip(botes, vivos) if v)
t = sum(c.values())
if t:
    print(f"  ROM   ({t} tiros):   FONDO {c.get('FONDO',0):3d} "
          f"({100*c.get('FONDO',0)/t:4.1f}%), LATERAL {c.get('LATERAL',0):3d} "
          f"({100*c.get('LATERAL',0)/t:4.1f}%)")

# validacion: vivos FONDO deben acabar el tramo
print("\nvalidacion fin de tramo (frames hasta el siguiente golpe):")
for etiqueta, sel in (("FONDO", "FONDO"), ("IN", "IN")):
    ds = []
    for k, ((i, fr, x, y), v) in enumerate(zip(botes, vivos)):
        if not v or clasifica(x, y) != sel:
            continue
        sig = [g for g in golpes if g > i]
        if sig:
            ds.append(sig[0] - i)
    if ds:
        ds.sort()
        print(f"  {etiqueta:6s} n={len(ds):3d} mediana {ds[len(ds)//2]:4d} f  "
          f"(>90 f = sin devolucion: {sum(1 for d in ds if d > 90)} = "
          f"{100*sum(1 for d in ds if d > 90)/len(ds):.0f}%)")
