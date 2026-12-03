from PIL import Image
from pathlib import Path

GODOT_SPR = Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\sprites")
PY_SPR = Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-py\assets\sprites")

im = Image.open(r"R:\Documents\Proyecto predeterminado\romtools\salida\skater_sheet_4f.png")
im.save(GODOT_SPR / "gimmick_skater.png")
im.save(PY_SPR / "gimmick_skater.png")
print("Saved 64x32 gimmick_skater.png to Godot and Python assets")
