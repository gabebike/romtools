p_ball = r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\src\sim\ball.gd"
with open(p_ball, "r", encoding="utf-8") as f:
    c = f.read()

target1 = "var g2: float = Court.G_JUEGO\nvar alive := true"
repl1 = "var g2: float = Court.G_JUEGO\nvar flag_saque_picado := false\nvar alive := true"

if target1 in c:
    c = c.replace(target1, repl1)
else:
    c = c.replace(target1.replace("\n", "\r\n"), repl1.replace("\n", "\r\n"))

target2 = """	if vy < -0.05:
		# rebote
		var e: float = s["restitution"]
		# conversion spin -> velocidad tangencial en el rebote
		var spin_impulso := spin * 0.0022
		vy = -vy * e"""

repl2 = """	if vy < -0.05:
		# rebote
		var e: float = s["restitution"]
		# conversion spin -> velocidad tangencial en el rebote
		var spin_impulso := spin * 0.0022
		# SNES $01:9A8D..$9A93: si $14C2 != 0 el impulso de entrada se fuerza a 512 subpx (~5.28 m/s)
		if flag_saque_picado:
			flag_saque_picado = false
			vy = 5.281 * e
		else:
			vy = -vy * e"""

if target2 in c:
    c = c.replace(target2, repl2)
else:
    c = c.replace(target2.replace("\n", "\r\n"), repl2.replace("\n", "\r\n"))

with open(p_ball, "w", encoding="utf-8") as f:
    f.write(c)

print("ball.gd actualizado con exito")

p_match = r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\src\sim\match.gd"
with open(p_match, "r", encoding="utf-8") as f:
    cm = f.read()

target_m = """		b.g1 = g1
		b.g2 = g2
		b.alive = true"""

repl_m = """		b.g1 = g1
		b.g2 = g2
		b.flag_saque_picado = (idx in [20, 21, 22, 23])
		b.alive = true"""

if target_m in cm:
    cm = cm.replace(target_m, repl_m)
else:
    cm = cm.replace(target_m.replace("\n", "\r\n"), repl_m.replace("\n", "\r\n"))

with open(p_match, "w", encoding="utf-8") as f:
    f.write(cm)

print("match.gd actualizado con exito")
