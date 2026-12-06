# -*- coding: utf-8 -*-
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for nombre, claves in (("HALLAZGOS.md", ("236",)), ("INFORME_FISICA_1A1.md", ("307/307", "222", "85"))):
    p = Path(r"R:\Documents\Proyecto predeterminado\romtools") / nombre
    lineas = p.read_text(encoding="utf-8", errors="replace").splitlines()
    print(f"=== {nombre} ===")
    for i, linea in enumerate(lineas, 1):
        if any(c in linea for c in claves):
            print(f"L{i}: {linea}")