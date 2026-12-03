import numpy as np
from PIL import Image

im = np.array(Image.open("R:/Documents/Proyecto predeterminado/romtools/salida/sheet_lodge_pal8.png"))
# check non zero pixels
ys, xs = np.where(im[30:45, 170:240, 3] > 0)
if len(xs) > 0:
    print(f"Lodge birds found at Y: {ys.min()+30}..{ys.max()+30}, X: {xs.min()+170}..{xs.max()+170}")
else:
    print("No pixels found in that range")
