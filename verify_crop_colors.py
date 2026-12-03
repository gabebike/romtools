from PIL import Image
import numpy as np

crop = np.array(Image.open(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e\resort_skater_fixed_crop.png"))
print("Crop shape:", crop.shape)
# Find magenta/red hair or tray colors in the promenade
# Resort skater has specific RGB colors from pal8
print("Promenade non-uniform colors:", len(np.unique(crop.reshape(-1, 3), axis=0)))
