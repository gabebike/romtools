from pathlib import Path

d = Path(r"R:\win\Smash Tennis (Europe).sfc").read_bytes()
B2A7 = list(d[0x00B2A7:0x00B350])
B277 = [d[0x00B277 + 2 * i] | (d[0x00B277 + 2 * i + 1] << 8) for i in range(32)]

log = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_tabla_golpes\golpes.log").read_text(
    encoding='utf-8', errors='replace').splitlines()
for i, l in enumerate(log):
    if l.startswith('ENT f=3080'):
        ent = {}
        for par in l.split()[1:]:
            k, _, v = par.partition('=')
            ent[k] = int(v, 16) if k in ('A', 'Y', 'char') else int(v)
        for par in log[i + 1].split()[1:]:
            k, _, v = par.partition('=')
            ent[k] = int(v, 16) if k in ('A', '30', '32') else int(v)
        for par in log[i + 2].split()[1:]:
            k, _, v = par.partition('=')
            if k == 'd2':
                ent['d2vx'] = int(v)
        print(ent)
        idx = (0x100 if ent['py'] >= 0xE0 else 0x108) - ent['py']
        p35 = (ent['spd'] * B2A7[idx]) >> 8
        pred = (p35 * ent['d2vx']) >> 8
        m = abs(ent['1422'])
        p32 = ent['32']
        print('idx', idx, 'mody', B2A7[idx], 'p35', p35, 'pred', pred, 'm', m, 'p32', p32)
        for p in range(max(0, 4 * p32 - 4), 4 * p32 + 5):
            print(p, 'N', p, 'F3', p + (p >> 3), 'F2', p + (p >> 2), 'B2', p - (p >> 2))
        break
