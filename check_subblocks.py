import numpy as np
from PIL import Image

crop = np.array(Image.open(r"R:\Documents\Proyecto predeterminado\romtools\salida\skater_extended.png"))
# Each 16x32 block:
for idx in range(8):
    x0 = idx * 16
    x1 = x0 + 16
    b = crop[0:32, x0:x1]
    cnt = np.sum(b[:, :, 3] > 0)
    print(f"Sub-block {idx} (col {128+x0}..{128+x1}): {cnt} solid px")
