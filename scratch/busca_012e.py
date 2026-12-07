# -*- coding: utf-8 -*-
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
raiz = Path(r"R:\Documents\Proyecto predeterminado\romtools")
claves = ("012E", "C3A2", "DD68", "C3D7", "C481", "C577", "C621", "C6E3")
for p in sorted(raiz.glob("*.py")):
    if p.name in ("HALLAZGOS.md",):
        continue
    try:
        texto = p.read_text(encoding="utf-8", errors="replace")
    except Exception:
        continue
    hits = [c for c in claves if c in texto.upper()]
    if hits:
        print(f"{p.name}: {', '.join(hits)}")
for p in sorted((raiz / "scratch").glob("*.py")):
    try:
        texto = p.read_text(encoding="utf-8", errors="replace")
    except Exception:
        continue
    hits = [c for c in claves if c in texto.upper()]
    if hits:
        print(f"scratch/{p.name}: {', '.join(hits)}")