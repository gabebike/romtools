import shutil
from pathlib import Path

SRC = Path(r"R:\Documents\Proyecto predeterminado\romtools\salida")
ART = Path(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e")

for name in ["test_beach_pan.png", "test_resort_pan.png", "test_mountain_pan.png"]:
    s = SRC / name
    if s.exists():
        shutil.copy(s, ART / name)
        print("Copied", name)
