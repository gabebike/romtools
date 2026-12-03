import glob
import re

for p in glob.glob(r"R:\Documents\Proyecto predeterminado\romtools\*.py"):
    try:
        with open(p, "r", encoding="utf-8", errors="ignore") as f:
            for i, line in enumerate(f):
                if "1402" in line or "1400" in line:
                    print(f"{p}:{i+1}: {line.strip()[:100]}")
    except Exception:
        pass
