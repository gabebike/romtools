from PIL import Image
from pathlib import Path

p = Path(r"R:\Documents\Mesen2\LuaScriptData\spc_oficiales\p0\of_k0_f04588_dx-10_dy+0.png")
ART = Path("C:/Users/gab3/.gemini/antigravity/brain/6e724ae1-b315-4bae-b609-3ede6b69822e")
Image.open(p).save(ART / "of_k0_sample.png")
print("Saved of_k0_sample.png")
