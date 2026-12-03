p_match = r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\src\sim\match.gd"
with open(p_match, "r", encoding="utf-8") as f:
    cm = f.read()

target_m = """	ball.g1 = g1
	ball.g2 = g2
	ball.alive = true"""

repl_m = """	ball.g1 = g1
	ball.g2 = g2
	ball.flag_saque_picado = (idx in [20, 21, 22, 23])
	ball.alive = true"""

if target_m in cm:
    cm = cm.replace(target_m, repl_m)
else:
    cm = cm.replace(target_m.replace("\n", "\r\n"), repl_m.replace("\n", "\r\n"))

with open(p_match, "w", encoding="utf-8") as f:
    f.write(cm)

print("match.gd actualizado con ball.flag_saque_picado con exito")
