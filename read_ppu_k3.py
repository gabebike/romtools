with open(r"R:\Documents\Mesen2\LuaScriptData\spc_pistas\ppu_k3.txt") as f:
    for line in f:
        if "scroll" in line or "Layers" in line or "color" in line:
            print(line.strip())
