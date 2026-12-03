p = r"R:\Documents\Proyecto predeterminado\smash-tennis-py\test.py"
with open(p, "r", encoding="utf-8") as f:
    c = f.read()

target = """from test_paridad_emulador import (
    test_paridad_vertical_wram,
    test_paridad_perspectiva_wram,
    test_paridad_rebote_wram,
    test_paridad_dpad_steering_wram,
)
check('Integrador vertical Z y Vz reproduce WRAM bit a bit', test_paridad_vertical_wram())
check('Escalado perspectiva Mode 7 X/Y reproduce WRAM (0 px error)', test_paridad_perspectiva_wram())
check('Rutina rebote y fricción reproduce WRAM bit a bit', test_paridad_rebote_wram())
check('D-Pad Steering y división hardware coinciden bit a bit', test_paridad_dpad_steering_wram())"""

repl = """from test_paridad_emulador import (
    test_paridad_vertical_wram,
    test_paridad_perspectiva_wram,
    test_paridad_rebote_wram,
    test_paridad_dpad_steering_wram,
    test_paridad_toss_wram,
    test_paridad_saque_vuelo_wram,
)
check('Integrador vertical Z y Vz reproduce WRAM bit a bit', test_paridad_vertical_wram())
check('Escalado perspectiva Mode 7 X/Y reproduce WRAM (0 px error)', test_paridad_perspectiva_wram())
check('Rutina rebote y fricción reproduce WRAM bit a bit', test_paridad_rebote_wram())
check('D-Pad Steering y división hardware coinciden bit a bit', test_paridad_dpad_steering_wram())
check('Dinámica de Toss reproduce WRAM en 41 frames bit a bit', test_paridad_toss_wram())
check('Vuelo saque y rebote con $14C2 reproducen WRAM bit a bit', test_paridad_saque_vuelo_wram())"""

if target in c:
    c = c.replace(target, repl)
else:
    # try replacing loosely
    c = c.replace(target.replace("\n", "\r\n"), repl.replace("\n", "\r\n"))

with open(p, "w", encoding="utf-8") as f:
    f.write(c)

print("test.py actualizado con exito")
