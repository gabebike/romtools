# -*- coding: utf-8 -*-
"""Valida la traza DIRECTA de sonda_rebote_v2.lua.

A diferencia de valida_rebote_307.py (que infiere $0126 desde la traza de
estado), aqui la sonda engancha la propia rutina $81:937A..$93E5 y escribe,
en el frame exacto del contacto:

    ENT  vz de entrada (ya integrada la gravedad), $D2, $D4, $0168, $14C2,
         $014E y $0126, $0128, $012A
    MUL  producto de $808B65 en $34/$35/$36
    RES  $1426 despues de STA $1426
    GRA  producto de $E0 * v_out antes de los LSR
    GRF  $0126 nuevo
    FIN  $D2/$D4/$1426/$141E/$1422/$014E tras INC $D2

Comprueba, sin inferir nada:

  1. RES.vz == floor(|ENT.vz| * coef / 256)          (o 512 si $14C2)
  2. MUL reconstruye el mismo producto de 24 bits
  3. GRA == 0xE0 * RES.vz
  4. GRF.g126 == ((GRA >> 8) >> 4) cuando la rutina reescribe la gravedad
  5. FIN.d2 == ENT.d2 + 1 y FIN.vz == RES.vz

Uso:
    python scratch/valida_rebote_v2.py [botes.log]
"""
from __future__ import annotations

import collections
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    r"R:\Documents\Mesen2\LuaScriptData\sonda_rebote_v2\botes.log")
ESTADO = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(
    r"R:\Documents\Mesen2\LuaScriptData\sonda_doble_pique\estado_v1.log")

NOMBRE = {128: "0x80", 153: "0x99", 166: "0xA6", 171: "0xAB",
          179: "0xB3", 192: "0xC0"}

# La sonda sigue corriendo despues de listo.txt hasta que Mesen termina; la
# ventana comparable con estado_v1.log es la de la traza de 32 000 frames.
FRAME_MAX = 31999


def carga(path: Path):
    eventos = []
    for linea in path.read_text(encoding="utf-8", errors="replace").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        partes = linea.split()
        tipo = partes[0]
        d = {}
        for t in partes[1:]:
            if "=" in t:
                k, v = t.split("=", 1)
                try:
                    d[k] = int(v)
                except ValueError:
                    pass
        eventos.append((tipo, d))
    return eventos


eventos = carga(PATH)

# Agrupa por frame conservando el orden.
por_frame = collections.OrderedDict()
for tipo, d in eventos:
    if "f" not in d:
        continue
    por_frame.setdefault(d["f"], []).append((tipo, d))

entradas = 0
vivos = 0
muertos = 0
ok_formula = 0
ok_mul = 0
ok_gra = 0
ok_grf = 0
ok_fin = 0
con_gra = 0
con_grf = 0
overrides = 0
fallos = []
por_coef = collections.Counter()
frames = []

for f, evs in por_frame.items():
    if f > FRAME_MAX:
        continue
    ent = next((d for t, d in evs if t == "ENT"), None)
    res = next((d for t, d in evs if t == "RES"), None)
    if ent is None or res is None:
        fallos.append((f, "sin ENT/RES", None))
        continue
    frames.append(f)
    entradas += 1
    if ent.get("c14e", 0) == 0:
        vivos += 1
    else:
        muertos += 1
    coef = ent["coef"]
    por_coef[coef] += 1
    if ent.get("c14c2", 0) != 0:
        overrides += 1
        base = 512
    else:
        base = abs(ent["vz"])
    esperado = (coef * base) >> 8
    if res["vz"] == esperado:
        ok_formula += 1
    else:
        fallos.append((f, "formula", (ent["vz"], coef, base, res["vz"],
                                      esperado, ent.get("c14c2"))))

    mul = next((d for t, d in evs if t == "MUL"), None)
    if mul is not None:
        # $34 es la palabra baja y $36 el byte alto del producto de 24 bits;
        # $35 es el byte medio, que es justo el resultado del rebote.
        producto = mul["p34"] | (mul["p36"] << 16)
        if producto == coef * base:
            ok_mul += 1
        else:
            fallos.append((f, "mul", (producto, coef * base)))
        if mul["p35"] != ((coef * base) >> 8) & 0xFF:
            fallos.append((f, "p35", (mul["p35"], ((coef * base) >> 8) & 0xFF)))

    gra = next((d for t, d in evs if t == "GRA"), None)
    if gra is not None:
        con_gra += 1
        gprod = gra["p34"] | (gra["p36"] << 16)
        if gprod == 0xE0 * res["vz"]:
            ok_gra += 1
        else:
            fallos.append((f, "gra", (gprod, 0xE0 * res["vz"])))

    grf = next((d for t, d in evs if t == "GRF"), None)
    if grf is not None:
        con_grf += 1
        derivada = ((0xE0 * res["vz"]) >> 8) >> 4
        # La rutina solo reescribe $0126 en el primer contacto desde el
        # ultimo golpe; en los demas $0126 persiste (se compara FIN/ENT).
        if grf["g126"] == derivada:
            ok_grf += 1
        elif ent["d2"] != 0:
            # contacto posterior: la gravedad no se toca, debe seguir igual
            if grf["g126"] == ent["g126"]:
                ok_grf += 1
            else:
                fallos.append((f, "grf_persistente",
                               (grf["g126"], ent["g126"], ent["d2"])))
        else:
            fallos.append((f, "grf", (grf["g126"], derivada)))

    fin = next((d for t, d in evs if t == "FIN"), None)
    if fin is not None:
        if fin["d2"] == ent["d2"] + 1 and fin["vz"] == res["vz"]:
            ok_fin += 1
        else:
            fallos.append((f, "fin", (ent["d2"], fin["d2"],
                                      res["vz"], fin["vz"])))

print(f"eventos ENT (f <= {FRAME_MAX}): {entradas}"
      f"  (vivos {vivos}, muertos {muertos})")
print(f"frames: {frames[0] if frames else '-'} .. {frames[-1] if frames else '-'}")
print("por coeficiente:")
for c, n in sorted(por_coef.items()):
    print(f"  0x{c:02X} {c:3d} {NOMBRE.get(c, '?'):4s}: {n}")
print(f"overrides $14C2: {overrides}")
print()
print(f"formula  floor(|vz_ent| * coef / 256): {ok_formula}/{entradas}")
print(f"producto $34/$35/$36 exacto          : {ok_mul}/{entradas}")
print(f"producto $E0 * v_out exacto          : {ok_gra}/{con_gra}"
      f"  (solo primer contacto, $D2 == 0)")
print(f"$0126 derivado / persistente         : {ok_grf}/{con_grf}")
print(f"INC $D2 y resultado final            : {ok_fin}/{entradas}")
# Comparacion con la ventana de estado (si existe): los contactos detectados
# por la traza por frame deben ser un subconjunto de los medidos aqui.
if ESTADO.exists():
    filas = []
    for linea in ESTADO.read_text(encoding="utf-8", errors="replace").splitlines():
        if not linea.startswith("f="):
            continue
        d = {}
        for t in linea.split():
            if "=" in t:
                k, v = t.split("=", 1)
                try:
                    d[k] = int(v)
                except ValueError:
                    pass
        if "f" in d:
            filas.append(d)
    viejos = set()
    for i in range(1, len(filas)):
        a, b = filas[i - 1], filas[i]
        if (a["bz"] > 0 and b["bz"] == 0
                and a["vz"] < 0 and b["vz"] > 0):
            viejos.add(b["f"])
    nuevos = set(frames)
    print(f"\ncruce con {ESTADO.name}:")
    print(f"  contactos en la traza de estado: {len(viejos)}")
    print(f"  contactos medidos por la sonda : {len(nuevos)}")
    faltan = viejos - nuevos
    extra = nuevos - viejos
    if faltan:
        print(f"  FALTAN en la sonda: {sorted(faltan)[:20]}")
    else:
        print("  todos los contactos de la traza estan en la sonda")
    if extra:
        print(f"  solo en la sonda (no detectados por la traza por frame): "
              f"{sorted(extra)}")

