from PIL import Image
import numpy as np

im_bg = Image.open(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e\test_resort_pan.png")
# test_resort_pan is 896x672 (scale 3.5x from 256x224)
# Let's see where the skater was drawn in test_resort_pan
# Let's inspect rows 150..350 in test_resort_pan
print("Mockup inspecting...")
