# -*- coding: utf-8 -*-
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
raices = [Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-py"), Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot")]
claves = ("time_scale", "VELOCIDAD", "velocidad_juego", "SPEED", "fixed_dt", "fixed_fps", "Engine.time", "time_scale")
for raiz in raices:
    print(f"=== {raiz.name} ===")
    for p in sorted(raiz.rglob("*")):
        if p.suffix.lower() not in (".py", ".gd", ".tscn", ".godot", ".json", ".md"):
            continue
        if any(part in (".git", ".godot", "__pycache__") for part in p.parts):
            continue
        try:
            t = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        hits = [c for c in claves if c in t]
        if hits:
            print(f"  {p.relative_to(raiz)}: {', '.join(hits)}")