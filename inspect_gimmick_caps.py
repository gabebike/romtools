from PIL import Image
import numpy as np

im_r = np.array(Image.open(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e\test_resort_pan.png"))
im_m = np.array(Image.open(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e\test_mountain_pan.png"))

print("Resort unique colors in upper promenade (y=100..250):", len(np.unique(im_r[100:250, :, :3].reshape(-1, 3), axis=0)))
print("Mountain unique colors in upper sky/canopy (y=20..150):", len(np.unique(im_m[20:150, :, :3].reshape(-1, 3), axis=0)))
