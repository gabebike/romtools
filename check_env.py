import os
from pathlib import Path

candidates = [
    r"R:\win\Smash Tennis (Europe).sfc",
    r"R:\win\Smash Tennis (Europe).sfc",
    os.path.expandvars(r"%TEMP%\opencode\smash.sfc"),
    r"R:\Documents\Proyecto predeterminado\romtools\smash.sfc",
    r"R:\Documents\Proyecto predeterminado\romtools\smash.sfc",
]
for p in candidates:
    print("ROM:", p, os.path.exists(p))

for d in [
    r"R:\Documents\Mesen2\LuaScriptData",
    r"R:\Documents\Mesen2\LuaScriptData",
    r"C:\Users\gab3\Documents\Mesen2\LuaScriptData",
    r"R:\Documents\Proyecto predeterminado\romtools\extraidos",
]:
    if os.path.exists(d):
        print("DIR:", d, sorted(os.listdir(d))[:40])

print("Mesen:", os.path.exists(r"C:\Users\gab3\AppData\Local\Programs\Mesen2\Mesen.exe"))
