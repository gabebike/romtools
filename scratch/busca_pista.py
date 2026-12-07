# -*- coding: utf-8 -*-
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
raiz = Path(r"R:\Documents\Proyecto predeterminado")
claves = ("COURT SELECT", "court select", "handler", "$B277", "$B2A7", "$0110", "rotacion", "rotación", "PISTAS", "COURTS")
for nombre in ("HALLAZGOS.md", "INFORME_FISICA_1A1.md"):
    p = raiz / "romtools" / nombre
    lineas = p.read_text(encoding="utf-8", errors="replace").splitlines()
    print(f"=== {nombre} ===")
    for i, linea in enumerate(lineas, 1):
        if any(c in linea for c in claves):
            print(f"L{i}: {linea[:180]}")