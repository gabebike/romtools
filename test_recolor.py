import os
import pygame
from PIL import Image
import numpy as np

pygame.init()
pygame.display.set_mode((1, 1), pygame.NOFRAME)

base_dir = r"R:\Documents\Proyecto predeterminado\smash-tennis-py"
anim_png = os.path.join(base_dir, "assets", "anim", "anim_atlas.png")

# Let's test with PIL / numpy to recolor quickly:
im = Image.open(anim_png).convert("RGBA")
arr = np.array(im)
print("Array shape:", arr.shape)
# Count unique RGBs
rgb = arr[:, :, :3]
alpha = arr[:, :, 3]
opaque_pixels = rgb[alpha > 0]
unique_colors = np.unique(opaque_pixels, axis=0)
print(f"Total unique opaque colors in atlas: {len(unique_colors)}")
