from PIL import Image
import numpy as np

im = Image.open(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e\test_beach_pan.png")
print("Beach captured size:", im.size)
# The image is 896x672 (which is 256x224 scaled 3.5x or similar). Let's check non-uniform colors in upper ocean area (y < 200)
arr = np.array(im)
print("Upper ocean unique colors:", len(np.unique(arr[0:150, :, :3].reshape(-1, 3), axis=0)))
