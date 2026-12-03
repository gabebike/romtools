"""busca_nombres.py - Busca los nombres de los personajes en la ROM en
todos los formatos posibles: ASCII plano, ASCII con separador $20, y como
secuencia de pares (glifo,attr).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

NOMBRES = ["MIKE", "DAN", "JOHN", "DARREN", "MATT", "MARK", "PETER", "PAUL",
           "IAN", "TONY", "BRIAN", "STEVE", "HELEN", "SUSAN", "JULIE",
           "ROSE", "CAROL", "MARINA", "KIRSTY", "NINA"]


def buscar(pat, etiqueta):
    i = 0
    hits = []
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        a = r.offset_to_addr(i)
        hits.append(a)
        i += 1
    print("%-28s %s" % (etiqueta, ["$%06X" % h for h in hits[:8]]
                        if hits else "NO"))


print("=== ASCII plano ===")
for n in NOMBRES:
    buscar(n.encode(), n)

print()
print("=== ASCII con separador $20 entre letras ===")
for n in NOMBRES:
    pat = b"\x20".join(bytes([c]) for c in n.encode())
    buscar(pat, n + " espaciado")

print()
print("=== pares (glifo, $20) con glifos ASCII ===")
for n in NOMBRES:
    pat = b"".join(bytes([c, 0x20]) for c in n.encode())
    buscar(pat, n + " pares")

print()
print("=== secuencias 'LETRA $20' largas en toda la ROM (bancos 00-03) ===")
import re
pat = re.compile(rb"(?:[\x41-\x5A]\x20){3,}")
vistos = set()
for banco in range(4):
    base = banco * 0x8000
    zona = d[base:base + 0x8000]
    for m in pat.finditer(zona):
        txt = m.group(0).decode("latin1")
        key = txt
        if key in vistos:
            continue
        vistos.add(key)
        print("  $%06X  %r" % (base + m.start(), txt))
