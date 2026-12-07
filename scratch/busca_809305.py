# -*- coding: utf-8 -*-
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
raiz = Path(r"R:\Documents\Proyecto predeterminado\romtools")
for p in sorted(raiz.glob("*.py")):
    try:
        t = p.read_text(encoding="utf-8", errors="replace")
    except Exception:
        continue
    if "809305" in t or "8093" in t and ("descom" in t.lower() or "decomp" in t.lower()):
        print(p.name)