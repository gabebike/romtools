# -*- coding: utf-8 -*-
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for nombre in ("HALLAZGOS.md", "INFORME_FISICA_1A1.md"):
    p = Path(r"R:\Documents\Proyecto predeterminado\romtools") / nombre
    texto = p.read_text(encoding="utf-8", errors="replace")
    print(f"=== {nombre}: {len(texto)} bytes ===")
    for clave in ("321/321", "307/307", "243", "238", "78", "69", "222", "85", "10 override", "11 override", "236", "5.250", "5.236"):
        n = texto.count(clave)
        if n:
            print(f"  {clave!r}: {n}")
    for i, linea in enumerate(texto.splitlines(), 1):
        if "43.2.1" in linea or "321/321" in linea or "243 vivos" in linea or "10 `override`" in linea:
            print(f"  L{i}: {linea[:150]}")