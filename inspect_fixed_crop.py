from PIL import Image
import numpy as np

im = Image.open(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e\resort_skater_fixed.png")
# Crop rows 0..200 (scale 3.5x, so 0..57 in native 224p)
# Native row 0..40 is y = 0..140 in this 896x672 image
crop = im.crop((200, 0, 700, 200))
crop.save(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e\resort_skater_fixed_crop.png")
print("Saved crop")
