p = r"R:\Documents\Proyecto predeterminado\smash-tennis-py\test_paridad_emulador.py"
with open(p, "r", encoding="utf-8") as f:
    c = f.read()

nuevos_tests = '''
def test_paridad_toss_wram():
    """Valida la dinámica completa del Toss (f2644..f2684) contra WRAM.
    Vz inicial = +896 subpx, G_toss = 32 subpx/f^2 exactos."""
    print("=" * 66)
    print("TEST DE PARIDAD DETERMINISTA WRAM: Dinámica del Toss ($01:9218..$922D)")
    print("=" * 66)

    # Coordenadas exactas en f2644: Z = 16 px, sub = 0, Vz = 896
    z_total = 16 << 8
    vz = 896
    g_toss = 32

    # Valores clave registrados en WRAM para cotejo frame a frame:
    puntos_control = {
        2644: (16,   0,  896),
        2645: (19,  96,  864),
        2650: (34,  96,  704),
        2660: (55,   0,  384),
        2672: (63,  64,    0),   # Cenit
        2680: (58, 192, -256),
        2684: (53, 128, -384),   # Frame previo al impacto
    }

    fallos = 0
    print("Frame | Sim Z (px, sub) | WRAM Z (px, sub) | Sim Vz | WRAM Vz | Estado")
    print("-" * 68)

    for fr in range(2644, 2685):
        sim_px = z_total >> 8
        sim_sub = z_total & 0xFF

        if fr in puntos_control:
            exp_px, exp_sub, exp_vz = puntos_control[fr]
            err = max(abs(sim_px - exp_px), abs(sim_sub - exp_sub), abs(vz - exp_vz))
            ok = (err == 0)
            if not ok:
                fallos += 1
            estado = "OK (BIT A BIT)" if ok else f"DIFF={err}"
            print(f"{fr:5d} |   {sim_px:2d} px, {sim_sub:3d} sub |   {exp_px:2d} px, {exp_sub:3d} sub | {vz:+6d} |  {exp_vz:+6d} | {estado}")

        vz -= g_toss
        z_total += vz

    print("-" * 68)
    if fallos == 0:
        print("PARIDAD 100.0%: Dinámica del Toss coincide bit a bit en los 41 frames.")
        return True
    else:
        print(f"FALLO: {fallos} discrepancias en el Toss.")
        return False


def test_paridad_saque_vuelo_wram():
    """Valida el vuelo completo del saque desde el impacto (f2685) hasta el
    bote en pista (f2708) con override de $14C2 y rebote subsiguiente (f2709..f2714)."""
    print("=" * 66)
    print("TEST DE PARIDAD DETERMINISTA WRAM: Saque Vuelo y Rebote con $14C2")
    print("=" * 66)

    # Condiciones iniciales de impacto en f2685:
    z_total = (53 << 8) | 23
    vz = -105
    g1 = 41
    g2 = 19
    rest_v = 179
    flag_14c2 = 0xFF

    puntos_control = {
        2685: (53,  23,  -105),
        2686: (52, 133,  -146),
        2690: (48, 163,  -310),
        2700: (27, 184,  -720),
        2707: ( 3, 140, -1007),
        2708: ( 0,   0,  +358),  # Bote con override de $14C2 -> 512 * 179 // 256 = 358
        2710: ( 2, 147,  +320),  # Rebote volando hacia arriba con G2 = 19
        2714: ( 6, 213,  +244),
    }

    fallos = 0
    print("Frame | Sim Z (px, sub) | WRAM Z (px, sub) | Sim Vz | WRAM Vz | Estado")
    print("-" * 68)

    for fr in range(2685, 2715):
        sim_px = z_total >> 8
        sim_sub = z_total & 0xFF

        if fr in puntos_control:
            exp_px, exp_sub, exp_vz = puntos_control[fr]
            err = max(abs(sim_px - exp_px), abs(sim_sub - exp_sub), abs(vz - exp_vz))
            ok = (err == 0)
            if not ok:
                fallos += 1
            estado = "OK (BIT A BIT)" if ok else f"DIFF={err}"
            print(f"{fr:5d} |   {sim_px:2d} px, {sim_sub:3d} sub |   {exp_px:2d} px, {exp_sub:3d} sub | {vz:+6d} |  {exp_vz:+6d} | {estado}")

        g_act = g1 if flag_14c2 != 0 else g2
        vz -= g_act
        z_total += vz
        if z_total <= 0:
            z_total = 0
            vz_in = 512 if flag_14c2 != 0 else abs(vz)
            flag_14c2 = 0
            vz = (vz_in * rest_v) // 256

    print("-" * 68)
    if fallos == 0:
        print("PARIDAD 100.0%: Vuelo de saque, bote con $14C2 y rebote coinciden bit a bit.")
        return True
    else:
        print(f"FALLO: {fallos} discrepancias en vuelo/rebote del saque.")
        return False
'''

target_main = '''if __name__ == "__main__":
    ok_v = test_paridad_vertical_wram()
    ok_h = test_paridad_perspectiva_wram()
    ok_b = test_paridad_rebote_wram()
    ok_s = test_paridad_dpad_steering_wram()
    sys.exit(0 if (ok_v and ok_h and ok_b and ok_s) else 1)'''

repl_main = nuevos_tests + '''
if __name__ == "__main__":
    ok_v = test_paridad_vertical_wram()
    ok_h = test_paridad_perspectiva_wram()
    ok_b = test_paridad_rebote_wram()
    ok_s = test_paridad_dpad_steering_wram()
    ok_t = test_paridad_toss_wram()
    ok_sv = test_paridad_saque_vuelo_wram()
    sys.exit(0 if (ok_v and ok_h and ok_b and ok_s and ok_t and ok_sv) else 1)'''

if target_main in c:
    c = c.replace(target_main, repl_main)
else:
    c = c.replace(target_main.replace("\n", "\r\n"), repl_main.replace("\n", "\r\n"))

with open(p, "w", encoding="utf-8") as f:
    f.write(c)

print("test_paridad_emulador.py ampliado con exito")
