"""diag2.py - (1) funcion contenedora real de lineas clave de match.gd con
ventana 400; (2) todos los accesos ROM a $1402 y $014E con opcode; (3)
paridad de gates _revisar_colision_cuerpo entre match.gd y match.py.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

GD = Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\src\sim\match.gd")
PY = Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-py\src\sim\match.py")

# ---------------------------------------------------------------- 1) funcs
lineas = GD.read_text(encoding="utf-8").splitlines()
print("=== match.gd: funcion contenedora (ventana 400) ===")
for n in (132, 343, 466, 531, 831, 909):
    func = "?"
    for k in range(n - 1, max(-1, n - 400), -1):
        m = re.match(r"\s*func\s+([\w_]+)", lineas[k])
        if m:
            func = m.group(1)
            break
    print("  L%-5d func=%-26s | %s" % (n, func, lineas[n - 1].strip()[:46]))

# ---------------------------------------------------------------- 2) ROM
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import disasm_range  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\accesos_1402_014e.txt")

OP = {
    0xAD: "LDA", 0x8D: "STA", 0x9C: "STZ", 0xCD: "CMP", 0x2C: "BIT",
    0xEE: "INC", 0xCE: "DEC", 0x1C: "TSB", 0x0C: "TSB", 0x9D: "STA,X",
    0xBD: "LDA,X", 0xBC: "LDY,X", 0xB9: "LDA,Y", 0x99: "STA,Y",
    0x3C: "BIT,X", 0x1A: "INC A", 0x3A: "DEC A",
}


def buscar(operandos: bytes, nombre: str) -> None:
    hits = []
    i = 0
    while True:
        i = d.find(operandos, i)
        if i < 0:
            break
        hits.append(i)
        i += 1
    with out.open("a", encoding="utf-8") as f:
        f.write("\n=== %s (%s): %d accesos ===\n" % (nombre, operandos.hex(" "), len(hits)))
        for i in hits:
            addr = r.offset_to_addr(i)
            op = d[i - 1] if i > 0 else 0
            nom = OP.get(op, "op%02X" % op)
            f.write("  $%06X  prev=%02X %s\n" % (addr, op, nom))


out.write_text("accesos absolutos a $1402 (02 14) y $014E (4e 01)\n", encoding="utf-8")
buscar(b"\x02\x14", "$1402")
buscar(b"\x4e\x01", "$014E")
print("\nROM ->", out)

# ------------------------------------------------- 3) paridad de gates
print("\n=== gates _revisar_colision_cuerpo: match.gd vs match.py ===")


def extraer(txt: str, nombre: str) -> str:
    m = re.search(r"def\s+%s\b.*?(?=\ndef\s|\Z)" % nombre, txt, re.S)
    return m.group(0) if m else ""


gd = extraer(GD.read_text(encoding="utf-8"), "_revisar_colision_cuerpo")
py = extraer(PY.read_text(encoding="utf-8"), "_revisar_colision_cuerpo")
print("  match.gd: %d lineas | match.py: %d lineas" % (gd.count("\n"), py.count("\n")))
for frag in ("estado", "in_play", "terrain_mode", "GOLPE_ALTURA", "RADIO_CUERPO",
             "ultimo_jugador", "caido", "dive_t", "golpe_t", "recibir_golpe_cuerpo",
             "_falla", "abs"):
    print("  %-22s gd=%d py=%d" % (frag, gd.count(frag), py.count(frag)))
print("\n--- match.py cuerpo ---")
print(py[:2600])
