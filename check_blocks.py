import numpy as np
from PIL import Image

im = np.array(Image.open(r"R:\Documents\Proyecto predeterminado\romtools\salida\sheet_resort_pal8.png"))

# Look at 16x32 blocks in y=28..60
# Let's see what each 16-px column block has:
for i in range(16):
    x0 = i * 16
    x1 = x0 + 16
    blk = im[28:60, x0:x1]
    px_count = np.sum(blk[:, :, 3] > 0)
    print(f"Block {i} (x={x0}..{x1}): {px_count} solid pixels")
