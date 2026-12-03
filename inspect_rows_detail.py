from PIL import Image
import numpy as np

im = np.array(Image.open(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\fondos\pista_512_resort.png"))

# Let's inspect rows around 80..180
# Where is the court baseline, fence, terrace, promenade walkway?
for y in range(80, 185, 5):
    # take central slice x=200..312
    sl = im[y, 200:312, :3]
    unique_colors = np.unique(sl, axis=0)
    print(f"Row {y:3d} (screen y @ pan 0: {y-129:3d}, @ pan 30: {y-129+30:3d}): {len(unique_colors)} colors, mean={tuple(sl.mean(axis=0).astype(int))}")
