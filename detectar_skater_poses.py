import numpy as np
from PIL import Image

im_resort = np.array(Image.open(r"R:\Documents\Proyecto predeterminado\romtools\salida\sheet_resort_pal8.png"))
# Let's see rows 24..64, cols 120..256
print("Resort shape:", im_resort.shape)
# Find non-transparent bounding boxes in row y=24..64
slice_y = im_resort[24:64, :]
alpha = slice_y[:, :, 3]
cols_with_pixels = np.where(alpha.max(axis=0) > 0)[0]
print("Cols with pixels in y=24..64:", cols_with_pixels)

# Check individual ranges
ranges = []
in_range = False
start = 0
for col in range(256):
    has_px = alpha[:, col].max() > 0
    if has_px and not in_range:
        in_range = True
        start = col
    elif not has_px and in_range:
        in_range = False
        ranges.append((start, col))
if in_range:
    ranges.append((start, 256))

print("Ranges of sprites:", ranges)
