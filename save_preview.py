from PIL import Image

im = Image.open(r"R:\Documents\Proyecto predeterminado\romtools\salida\skater_sheet_4f.png")
im.resize((64*4, 32*4), Image.NEAREST).save(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e\skater_sheet_4f_preview.png")
print("Saved preview")
