"""Valida la tabla ROM, rom_puntero, rom_t y rom_vx de shots.py."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(RAIZ / "smash-tennis-py"))
sys.path.insert(0, str(RAIZ / "romtools"))
from snes import SNESRom  # noqa: E402
from src.sim import shots  # noqa: E402

fallos = 0

# 0) el volcado hex es la ROM tal cual
r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
o0 = r.to_offset(0x01806B)
real = d[o0:o0 + 1606].hex()
if real != shots.ROM_TABLA_HEX:
    print("FALLA el hex no coincide con la ROM")
    fallos += 1
else:
    print("volcado ROM: 1606 bytes identicos")

# 1) los 98 registros vivos, leidos por su direccion real
pat = re.compile(
    r"^ENT f=(\d+) A=([0-9A-F]+) Y=([0-9A-F]+) spd=(\d+) b1=(\d+)"
    r" g1=(\d+) g2=(\d+) id=(\d+) char=([0-9A-F]+) px=(\d+) py=(\d+)"
    r" pz=(\d+) bx=(\d+) by=(\d+) bz=(\d+)")
hits = []
for ln in Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_tabla_golpes\golpes.log").read_text(
        encoding="utf-8", errors="replace").splitlines():
    m = pat.match(ln)
    if m:
        g = m.groups()
        hits.append(dict(f=int(g[0]), A=int(g[1], 16), Y=int(g[2], 16),
                         spd=int(g[3]), b1=int(g[4]), g1=int(g[5]),
                         g2=int(g[6]), X=int(g[7]), py=int(g[10]),
                         bz=int(g[14])))

ok = 0
for h in hits:
    if shots.rom_registro(h["A"]) == (h["spd"], h["b1"], h["g1"], h["g2"]):
        ok += 1
    else:
        print(f"  FALLA registro f={h['f']} A=${h['A']:04X}")
print(f"registros vivos: {ok}/{len(hits)}")
fallos += len(hits) - ok

# 2) punteros deterministas (los que no dependen del bloque ni del offset)
ok = mal = 0
for h in hits:
    t, A = h["X"] // 2, h["A"]
    esperado = None
    if 4 <= t <= 7:
        esperado = 0x8601 + 4 * (t - 4)
    elif t in (20, 21) and 0xCC <= h["py"] < 0x12C:
        esperado = 0x8605
    elif t in (22, 23) and 0xCC <= h["py"] < 0x12C:
        esperado = 0x860D
    elif t in (24, 26):
        esperado = 0x8659
    elif t in (25, 27):
        esperado = 0x865D
    elif t == 28:
        esperado = 0x8661 + (A - 0x8661)
    elif t == 29:
        esperado = 0x8671 + (A - 0x8671)
    elif t == 31:
        esperado = 0x8691 + (A - 0x8691)
    if esperado is None:
        continue
    off7c = 0
    if t == 28:
        off7c = A - 0x8661
    elif t == 29:
        off7c = A - 0x8671
    off7e = A - 0x8691 if t == 31 else 0
    if shots.rom_puntero(t, altura=h["bz"], py=h["py"],
                         off7c=off7c, off7e=off7e) == esperado:
        ok += 1
    else:
        mal += 1
        print(f"  FALLA puntero f={h['f']} t={t} A=${A:04X}")
print(f"punteros deterministas: {ok}/{ok + mal}")
fallos += mal

# 3) el resto: con el estado minimo inferido del propio A, rom_puntero
#    tiene que devolver A (comprueba la formula del handler, no el estado)
ok = mal = 0
for h in hits:
    t, A = h["X"] // 2, h["A"]
    kw = dict(altura=h["bz"], py=h["py"])
    if t <= 3:
        kw["bloque"] = A - (0x17, 0x1B, 0x1F, 0x23)[t]
    elif 8 <= t <= 19:
        r4 = (t - 8) % 4
        if r4 in (0, 2):
            kw["off7a"] = A - 0x8631
        elif h["bz"] >= 0x0E:
            kw["off7a"] = A - 0x8645
        else:
            kw["off78"] = A - (0x8611 if r4 == 1 else 0x8621)
    elif t in (20, 21) and not (0xCC <= h["py"] < 0x12C):
        kw["bloque"] = A - 0x1B
    elif t in (22, 23) and not (0xCC <= h["py"] < 0x12C):
        kw["bloque"] = A - 0x23
    elif t == 32:
        kw["bloque"] = A - 0x0F
    elif t == 33:
        kw["bloque"] = A - 0x13
    else:
        continue
    if shots.rom_puntero(t, **kw) == A:
        ok += 1
    else:
        mal += 1
        print(f"  FALLA handler f={h['f']} t={t} A=${A:04X}")
print(f"handlers con estado inferido: {ok}/{ok + mal}")
fallos += mal

# 3b) bloque de personaje: 20 bloques jugables y fallback estable
ok = 0
for i in range(20):
    esperado = 0x806B + 0x37 * i
    if shots.rom_bloque_para_personaje(i) == esperado:
        ok += 1
    else:
        print(f"  FALLA bloque personaje {i}")
print(f"bloques jugables: {ok}/20")
fallos += 20 - ok
if shots.rom_bloque_para_personaje(20) != 0x806B:
    print("  FALLA el bloque 20 debe volver al 0")
    fallos += 1
if shots.rom_puntero(0) != 0x8082:
    print("  FALLA rom_puntero(0) por defecto debe ser bloque 0 + $17")
    fallos += 1

# 4) rom_t contra los 396 T reales
LOG = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_b553\b553.log")
pat2 = re.compile(
    r"^(ENT|RET|POS|NEG) f=(\d+) .*?A=([0-9A-F]+) Vz=(-?\d+) z=(\d+)"
    r" g1=(\d+) g2=(\d+)")
entradas = {}
for ln in LOG.read_text(encoding="utf-8", errors="replace").splitlines():
    m = pat2.match(ln)
    if not m:
        continue
    tag, f, A, Vz, z, g1, g2 = m.groups()
    f = int(f)
    if tag == "ENT":
        entradas[f] = dict(vz=int(Vz), z=int(z), g1=int(g1), g2=int(g2))
    elif tag == "RET":
        entradas[f]["T"] = int(A, 16)

ok = mal = 0
for f, e in sorted(entradas.items()):
    if "T" not in e:
        continue
    if shots.rom_t(e["vz"], e["g1"], e["g2"], e["z"]) == e["T"]:
        ok += 1
    else:
        mal += 1
        print(f"  FALLA T f={f}")
print(f"rom_t: {ok}/{ok + mal} exactos")
fallos += mal

# 5) rom_vx contra las divisiones capturadas
pat3 = re.compile(
    r"^(POS|NEG) f=(\d+) .*?Vz=(-?\d+) z=(\d+) g1=(\d+) g2=(\d+)"
    r".*?T=(\d+) dx=(\d+) Vx(?:abs)?=(\d+) div37=(\d+)")
ok = mal = 0
for ln in LOG.read_text(encoding="utf-8", errors="replace").splitlines():
    m = pat3.match(ln)
    if not m:
        continue
    tag, f, Vz, z, g1, g2, T, dx, vx, div37 = m.groups()
    T, dx, vx, div37 = int(T), int(dx), int(vx), int(div37)
    if div37 != (dx * 256) // T:
        mal += 1
        print(f"  FALLA division f={f}")
        continue
    signo = -1 if tag == "NEG" else 1
    if shots.rom_vx(signo * dx, T) == signo * vx:
        ok += 1
    else:
        mal += 1
        print(f"  FALLA Vx f={f}")
print(f"rom_vx: {ok}/{ok + mal} exactos")
fallos += mal

print("TODO OK" if fallos == 0 else f"{fallos} FALLOS")
sys.exit(1 if fallos else 0)
