from PIL import Image
import numpy as np

im_playa = Image.open(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\fondos\pista_512_playa.png").convert("RGBA")
# Check where the water ends and sand begins
# In pista_512_playa:
arr = np.array(im_playa)
for y in range(80, 185, 10):
    sl = arr[y, 200:312, :3]
    print(f"Playa Row {y:3d} (Screen y @ pan 0: {y-129:3d}): mean RGB={tuple(sl.mean(axis=0).astype(int))}")
