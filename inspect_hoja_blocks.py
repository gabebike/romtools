from PIL import Image
import numpy as np
from pathlib import Path

im = Image.open(r"R:\Documents\Proyecto predeterminado\romtools\extraidos\hoja_obj_pal8.png")
print("hoja_obj_pal8 size:", im.size)
# The image is 1280x640. If each tile is 16x16 or 32x32:
# Let's find all non-empty regions in the image
arr = np.array(im)
print("arr shape:", arr.shape)
# Count non-black/non-transparent pixels in 16x16 blocks
blocks_y = arr.shape[0] // 16
blocks_x = arr.shape[1] // 16

non_empty = []
for by in range(blocks_y):
    for bx in range(blocks_x):
        block = arr[by*16:(by+1)*16, bx*16:(bx+1)*16]
        # if more than 5 non-zero pixels
        if np.sum(block > 0) > 5:
            non_empty.append((by, bx))

print(f"Total 16x16 blocks: {len(non_empty)} non-empty blocks")
