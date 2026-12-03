from PIL import Image

im = Image.open(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\fondos\pista_512_resort.png")
# The court is around center (256, 256)
# Let's crop the top half behind the baseline (y: 100 to 220, x: 200 to 320)
crop1 = im.crop((180, 120, 332, 220))
crop1.save(r"R:\Documents\Proyecto predeterminado\romtools\salida\resort_behind_net.png")
print("Saved crop to salida/resort_behind_net.png")
