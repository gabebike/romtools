from PIL import Image
import numpy as np

im = np.array(Image.open(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e\resort_terrace_detail.png"))
# The crop is 70 rows tall (corresponding to y=70..140 in pista_512)
# Let's inspect the rows in the crop:
for r in range(0, 70, 5):
    y_pista = 70 + r
    y_scr_pan0 = y_pista - 129
    y_scr_pan42 = y_scr_pan0 + 42
    sl = im[r, 50:150, :3]
    print(f"Crop r={r:2d} -> Pista Y={y_pista:3d} (Screen @pan0={y_scr_pan0:3d}, @pan42={y_scr_pan42:3d}): mean RGB={tuple(sl.mean(axis=0).astype(int))}")
