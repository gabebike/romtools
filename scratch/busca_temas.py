# -*- coding: utf-8 -*-
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
raiz = Path(r"R:\Documents\Proyecto predeterminado\romtools")
claves = ("buceo", "Buceo", "BUCEO", "dive", "Dive", "DIVE", "potencia", "POTENCIA", "B277", "B2A7", "adelante", "atras", "direccional", "DIRECCIONAL", "pad", "PAD", "carrera", "corriendo")
for nombre in ("HALLAZGOS.md", "INFORME_FISICA_1A1.md", "REQUERIMIENTOS.md", "PROMPT_CONTINUACION.md"):
    p = raiz.parent / nombre if (raiz.parent / nombre).exists() else raiz / nombre
    if not p.exists():
        continue
    print(f"=== {p} ===")
    for i, linea in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if any(c in linea for c in claves):
            print(f"L{i}: {linea[:200]}")