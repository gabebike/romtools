p = r"R:\Documents\Proyecto predeterminado\smash-tennis-py\src\sim\match.py"
with open(p, "r", encoding="utf-8") as f:
    c = f.read()

target = """        b.g1 = g1
        b.g2 = g2
        b.alive = True"""

repl = """        b.g1 = g1
        b.g2 = g2
        b.flag_saque_picado = (idx in (20, 21, 22, 23))
        b.alive = True"""

if target in c:
    c = c.replace(target, repl)
else:
    c = c.replace(target.replace("\n", "\r\n"), repl.replace("\n", "\r\n"))

with open(p, "w", encoding="utf-8") as f:
    f.write(c)

print("match.py actualizado con exito")
