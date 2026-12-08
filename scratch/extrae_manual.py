"""Extrae el texto del manual de Smash Tennis (PDF de gamesdatabase)."""
from __future__ import annotations

import sys
from pathlib import Path

import pypdf

pdf = Path(r"C:\Users\gab3\AppData\Local\Temp\smash_manual.pdf")
out = Path(r"C:\Users\gab3\AppData\Local\Temp\smash_manual.txt")

lector = pypdf.PdfReader(str(pdf))
lineas = [f"paginas: {len(lector.pages)}"]
for i, pag in enumerate(lector.pages, 1):
    lineas.append("\n" + "=" * 70)
    lineas.append(f"PAGINA {i}")
    lineas.append("=" * 70)
    try:
        lineas.append(pag.extract_text() or "(sin texto)")
    except Exception as exc:  # noqa: BLE001
        lineas.append(f"(error: {exc})")

out.write_text("\n".join(lineas), encoding="utf-8")
print("OK", out, len(lector.pages), "paginas")
