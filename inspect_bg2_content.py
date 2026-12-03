import numpy as np
from PIL import Image
from pathlib import Path

SALIDA = Path(r"R:\Documents\Proyecto predeterminado\romtools\salida")

for name in ["resort", "lodge", "playa", "montana"]:
    im = Image.open(SALIDA / f"raw_bg2_{name}.png")
    arr = np.array(im)
    alpha = arr[:, :, 3]
    nonzero_rows = np.where(alpha.any(axis=1))[0]
    if len(nonzero_rows) > 0:
        print(f"=== {name} BG2 ===")
        print(f"  Non-empty Y range: [{nonzero_rows.min()}, {nonzero_rows.max()}] (total {len(nonzero_rows)} rows)")
        # split into horizontal bands
        # find unique tile clusters
        ys = nonzero_rows
        print(f"  First 10 non-empty rows: {ys[:10]}")
        print(f"  Last 10 non-empty rows: {ys[-10:]}")
