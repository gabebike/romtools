from PIL import Image
import numpy as np

im = Image.open(r"R:\Documents\Proyecto predeterminado\romtools\salida\resort_behind_net.png")
arr = np.array(im)
print("Crop shape:", arr.shape)
# Are there skin/character colors in this crop?
# Player colors: red shirt (198,0,0) or (206,41,16) or skin (239,173,99)
mask_skin = (arr[:, :, 0] > 200) & (arr[:, :, 1] > 140) & (arr[:, :, 2] < 120)
print("Skin-like pixels in crop:", np.count_nonzero(mask_skin))
mask_red = (arr[:, :, 0] > 180) & (arr[:, :, 1] < 50) & (arr[:, :, 2] < 50)
print("Red shirt-like pixels in crop:", np.count_nonzero(mask_red))
