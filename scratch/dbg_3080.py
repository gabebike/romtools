from pathlib import Path

log = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_tabla_golpes\golpes.log").read_text(
    encoding='utf-8', errors='replace').splitlines()
for i, l in enumerate(log):
    if l.startswith('ENT f=3080'):
        print('\n'.join(log[i:i + 3]))
        break
