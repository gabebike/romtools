p = r"R:\Documents\Proyecto predeterminado\smash-tennis-py\src\sim\ball.py"
with open(p, "r", encoding="utf-8") as f:
    c = f.read()

# 1. Add flag_saque_picado to Ball dataclass
target1 = "    g2: float = G\n    alive: bool = True"
target1_crlf = "    g2: float = G\r\n    alive: bool = True"
repl1 = "    g2: float = G\n    flag_saque_picado: bool = False\n    alive: bool = True"
repl1_crlf = "    g2: float = G\r\n    flag_saque_picado: bool = False\r\n    alive: bool = True"

if target1 in c:
    c = c.replace(target1, repl1)
elif target1_crlf in c:
    c = c.replace(target1_crlf, repl1_crlf)

# 2. Add serve override in _resolver_suelo
target2 = """        if b.vy < -0.05:
            # rebote
            e = s.restitution
            # conversion spin -> velocidad tangencial en el rebote
            spin_impulso = b.spin * 0.0022
            b.vy = -b.vy * e"""

repl2 = """        if b.vy < -0.05:
            # rebote
            e = s.restitution
            # conversion spin -> velocidad tangencial en el rebote
            spin_impulso = b.spin * 0.0022
            # SNES $01:9A8D..$9A93: si $14C2 != 0 el impulso de entrada se fuerza a 512 subpx (~5.28 m/s)
            if b.flag_saque_picado:
                b.flag_saque_picado = False
                b.vy = 5.281 * e
            else:
                b.vy = -b.vy * e"""

if target2 in c:
    c = c.replace(target2, repl2)
else:
    c = c.replace(target2.replace("\n", "\r\n"), repl2.replace("\n", "\r\n"))

with open(p, "w", encoding="utf-8") as f:
    f.write(c)

print("ball.py actualizado con exito")
