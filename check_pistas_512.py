from PIL import Image

for name in ["resort", "playa", "estadio", "templo", "cesped"]:
    im = Image.open(rf"R:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\fondos\pista_512_{name}.png")
    print(f"pista_512_{name}: size={im.size} mode={im.mode}")
