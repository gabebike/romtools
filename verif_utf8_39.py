"""verif_utf8_39.py - Comprueba que HALLAZGOS.md sigue en UTF-8 valido sin BOM
y que la seccion 39 no arrastro caracteres rotos (mojibake).
"""
from __future__ import annotations

from pathlib import Path

f = Path(r"R:\Documents\Proyecto predeterminado\romtools\HALLAZGOS.md")
b = f.read_bytes()

assert b[:3] != b"\xef\xbb\xbf", "hay BOM"
try:
    t = b.decode("utf-8")
except UnicodeDecodeError as e:
    raise SystemExit("UTF-8 ROTO: %s" % e)

i = t.find("## 39.")
assert i > 0, "no aparece la seccion 39"
sec = t[i:]

# Mojibake tipico de latin1-cifrado: secuencias que no deberian existir.
malos = ["\ufffd", "Ã", "Â", "â€", "�"]
for m in malos:
    if m in sec:
        raise SystemExit("mojibake en 39: %r" % m)

print("UTF-8 OK, sin BOM")
print("seccion 39: %d chars, %d lineas" % (len(sec), sec.count("\r\n")))
print("acentos en 39:", sum(sec.count(c) for c in "áéíóúñÁÉÍÓÚÑ"))
print("secciones 39.x:", sec.count("### 39."))
print("termina en:", repr(t[-60:]))
