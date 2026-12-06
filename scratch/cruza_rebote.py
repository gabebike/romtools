# -*- coding: utf-8 -*-
"""Cruza la sonda directa (botes.log) con la traza por frame (estado_v1.log).

La sonda engancha la rutina y mide $014E *antes* del rebote; la traza
por frame lo lee *despues*.  Esa diferencia explica los contactos que
entran con $014E == 0 y salen con $014E == 65535: son los que cierran el
punto en ese mismo bote.  Tambien lista los contactos que el detector
por frame no ve (patron de 3 frames: bz>0, bz=0 con vz<0, bz=0 con vz>0).

Uso:
    python scratch/cruza_rebote.py
"""
from __future__ import annotations

import collections
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BOTES = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_rebote_v2\botes.log")
ESTADO = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_doble_pique\estado_v1.log")


def carga_lineas(path: Path):
    for linea in path.read_text(encoding="utf-8", errors="replace").splitlines():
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
            yield d


def carga_botes(path: Path):
    eventos = collections.OrderedDict()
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
        if "f" in d:
            eventos.setdefault(d["f"], {})[tipo] = d
    return eventos


filas = {d["f"]: d for d in carga_lineas(ESTADO)}
viejos = set()
for f, b in filas.items():
    a = filas.get(f - 1)
    if a is None:
        continue
    if a["bz"] > 0 and b["bz"] == 0 and a["vz"] < 0 and b["vz"] > 0:
        viejos.add(f)

FRAME_MAX = max(filas)
botes = {f: e for f, e in carga_botes(BOTES).items() if f <= FRAME_MAX}
nuevos = set(botes)

print(f"ventana: f <= {FRAME_MAX}")
print(f"traza de estado: {len(viejos)} contactos")
print(f"sonda directa : {len(nuevos)} contactos")
print(f"extras         : {len(nuevos - viejos)}")
print(f"faltan en sonda: {len(viejos - nuevos)}")

# Reparto por $014E al entrar en la rutina.
alive_all = sum(1 for f, e in botes.items() if e["ENT"].get("c14e", 0) == 0)
dead_all = len(nuevos) - alive_all
print(f"\n$014E al ENTRAR (sonda): vivos {alive_all}, muertos {dead_all}")

alive_old = sum(1 for f in viejos if botes[f]["ENT"].get("c14e", 0) == 0)
dead_old = len(viejos) - alive_old
print(f"$014E al ENTRAR (307 traza): vivos {alive_old}, muertos {dead_old}")

# Contactos que cambian de estado en el propio frame.
trans = []
for f in sorted(viejos):
    ent = botes[f]["ENT"]
    fin = botes[f].get("FIN", {})
    est = filas[f]
    if ent.get("c14e", 0) == 0 and est.get("c14e", 0) != 0:
        trans.append((f, ent.get("d2"), fin.get("d2"), ent.get("d4"),
                      fin.get("d4"), botes[f]["RES"]["vz"]))
print(f"\nvivos que mueren en el mismo bote: {len(trans)}")
for f, d2, d2f, d4, d4f, vz in trans:
    print(f"  f={f} d2 {d2}->{d2f} d4 {d4}->{d4f} v_out={vz}")

# Extras: clasificacion.
print("\nextras (fuera del detector por-frame):")
for f in sorted(nuevos - viejos):
    ent = botes[f]["ENT"]
    motivo = []
    if f < min(filas):
        motivo.append("antes de la ventana")
    elif f > max(filas):
        motivo.append("despues de la ventana")
    else:
        a = filas.get(f - 1)
        if a is not None and a["bz"] == 0:
            motivo.append("bz ya era 0 (patron de 3 frames)")
        else:
            motivo.append("detector no lo ve")
    if ent.get("c14e", 0) != 0:
        motivo.append("pelota ya muerta")
    print(f"  f={f} c14e={ent.get('c14e')} d2={ent.get('d2')} "
          f"vz={ent.get('vz')} -> {', '.join(motivo)}")
