"""hex_final39.py - Hex del final de HALLAZGOS.md para ver si el caracter de
seccion (\u00a7 = c2 a7) quedó intacto o se corrompió a U+FFFD (ef bf bd).
"""
from __future__ import annotations

from pathlib import Path

b = Path(r"R:\Documents\Proyecto predeterminado\romtools\HALLAZGOS.md").read_bytes()
print("ultimos 80 bytes:")
print(" ", b[-80:].hex(" "))
print("busca ef bf bd (U+FFFD):", b.count(b"\xef\xbf\xbd"))
print("busca c2 a7 (\u00a7):", b.count(b"\xc2\xa7"))
# las 4 ultimas lineas en latin1 crudo para verlo sin dependencia de consola
lineas = b.split(b"\r\n")
for ln in lineas[-5:]:
    print("  RAW:", ln.decode("utf-8", errors="replace"))
