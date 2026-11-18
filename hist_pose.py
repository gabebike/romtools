# -*- coding: utf-8 -*-
"""Histograma de colores de una pose fuente (RGBA)."""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ANIM = Path(r"R:\Documents\Proyecto predeterminado\romtools"
            r"\salida\anim")

doc = json.loads((ANIM / "anim.json").read_text(encoding="utf-8"))
for h in sys.argv[1:]:
    p = doc["poses"][h]
    a = np.asarray(Image.open(ANIM / p["png"]).convert("RGBA"))
    m = a[:, :, 3] > 0
    c = Counter(map(tuple, a[m][:, :3]))
    print(h, p.get("lado"), "%sx%s" % (p.get("w"), p.get("h")))
    for col, n in c.most_common(12):
        print("   %s x%d" % (str(col), n))
