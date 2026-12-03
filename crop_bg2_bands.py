from PIL import Image
from pathlib import Path

SALIDA = Path(r"R:\Documents\Proyecto predeterminado\romtools\salida")

# playa: rows 0..128
im_playa = Image.open(SALIDA / "raw_bg2_playa.png")
im_playa.crop((0, 0, 512, 128)).save(SALIDA / "bg2_playa_top128.png")

# resort: rows 72..200
im_resort = Image.open(SALIDA / "raw_bg2_resort.png")
im_resort.crop((0, 72, 512, 200)).save(SALIDA / "bg2_resort_mid.png")

# lodge: rows 0..128
im_lodge = Image.open(SALIDA / "raw_bg2_lodge.png")
im_lodge.crop((0, 0, 512, 128)).save(SALIDA / "bg2_lodge_top128.png")

print("Saved crops of BG2")
