"""OCR de las paginas del manual de Smash Tennis con RapidOCR."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pymupdf
from rapidocr_onnxruntime import RapidOCR

pdf = Path(r"C:\Users\gab3\AppData\Local\Temp\smash_manual.pdf")
sal = Path(r"C:\Users\gab3\AppData\Local\Temp\smash_manual_ocr.txt")
inicio = int(sys.argv[1]) if len(sys.argv) > 1 else 5
fin = int(sys.argv[2]) if len(sys.argv) > 2 else 14

doc = pymupdf.open(str(pdf))
ocr = RapidOCR()
lineas: list[str] = []
t0 = time.time()
for n in range(inicio, min(fin, len(doc)) + 1):
    pag = doc[n - 1]
    pix = pag.get_pixmap(dpi=220)
    png = Path(r"C:\Users\gab3\AppData\Local\Temp\manual_pag.png")
    pix.save(str(png))
    res, _ = ocr(str(png))
    lineas.append("\n" + "=" * 70)
    lineas.append(f"PAGINA PDF {n}")
    lineas.append("=" * 70)
    if not res:
        lineas.append("(sin texto)")
        continue
    # ordenar por filas (y) y luego x
    cajas = []
    for caja, texto, conf in res:
        ys = [p[1] for p in caja]
        xs = [p[0] for p in caja]
        cajas.append((min(ys), min(xs), texto, conf))
    cajas.sort()
    fila_y = None
    fila: list[tuple[float, str]] = []
    for y, x, texto, conf in cajas:
        if fila_y is None or abs(y - fila_y) <= 12:
            fila.append((x, texto))
            fila_y = y if fila_y is None else fila_y
        else:
            fila.sort()
            lineas.append(" ".join(t for _, t in fila))
            fila = [(x, texto)]
            fila_y = y
    if fila:
        fila.sort()
        lineas.append(" ".join(t for _, t in fila))
    print(f"pag {n}: {len(res)} cajas, {time.time() - t0:.1f}s", flush=True)

sal.write_text("\n".join(lineas), encoding="utf-8")
print("OK ->", sal)
