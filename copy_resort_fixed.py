import shutil
from pathlib import Path

src = Path(r"R:\Documents\Proyecto predeterminado\romtools\salida\resort_skater_fixed.png")
dst = Path(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e\resort_skater_fixed.png")
shutil.copy(src, dst)
print("Copied resort_skater_fixed.png")
