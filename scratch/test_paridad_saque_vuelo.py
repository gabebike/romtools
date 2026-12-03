import csv
import struct
from pathlib import Path

# Load rally trace
wram_path = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica\wram.bin")
data_w = wram_path.read_bytes()
paso_w = 4 + 8192
n = len(data_w) // paso_w

wram_frames = {}
for i in range(n):
    off_w = i * paso_w
    fr = struct.unpack_from("<I", data_w, off_w)[0]
    w = data_w[off_w + 4 : off_w + 4 + 8192]
    wram_frames[fr] = {
        'vx': struct.unpack_from("<h", w, 0x141E)[0],
        'vy': struct.unpack_from("<h", w, 0x1422)[0],
        'vz': struct.unpack_from("<h", w, 0x1426)[0],
        'z_px': w[0x1433],
        'z_sub': w[0x1432],
        'flag_14c2': w[0x14C2],
    }

print("=" * 80)
print("TEST DE PARIDAD DETERMINISTA: VUELO Y REBOTE DEL SAQUE (Frames 2685 a 2714)")
print("=" * 80)

# Frame 2685 initial conditions from WRAM
f_start = 2685
w0 = wram_frames[f_start]
z_total = (w0['z_px'] << 8) | w0['z_sub']
vz = w0['vz']
g1 = 41
g2 = 19
rest_v = 179 # Grass
flag_14c2 = 0xFF

fallos = 0
print(f"{'Frame':>5} | {'Sim Z (px,sub)':>14} | {'WRAM Z (px,sub)':>15} | {'Sim Vz':>6} | {'WRAM Vz':>7} | {'Estado':>6}")
print("-" * 80)

for fr in range(2685, 2715):
    w = wram_frames[fr]
    w_z = (w['z_px'] << 8) | w['z_sub']
    w_vz = w['vz']
    
    sim_px = z_total >> 8
    sim_sub = z_total & 0xFF
    err_z = abs(z_total - w_z)
    err_vz = abs(vz - w_vz)
    err = max(err_z, err_vz)
    
    estado = "OK" if err == 0 else f"ERR({err})"
    if err > 0:
        fallos += 1
    
    if fr <= 2690 or fr >= 2706 or err > 0:
        print(f"{fr:>5} | {sim_px:>5}px, {sim_sub:>3}sub | {w['z_px']:>6}px, {w['z_sub']:>3}sub | {vz:>6} | {w_vz:>7} | {estado:>6}")
    
    # Tick fisica SNES:
    # 1. Integracion vertical
    # En SNES ($01:9218..$922D):
    # vz -= g
    # z += vz
    # Si z <= 0 (impacto en suelo):
    #   z = 0
    #   si flag_14c2 != 0:
    #      vz_in = 512
    #      flag_14c2 = 0
    #   sino:
    #      vz_in = abs(vz)
    #   vz = (vz_in * rest_v) // 256
    
    g_act = g1 if flag_14c2 != 0 else g2
    vz -= g_act
    z_total += vz
    if z_total <= 0:
        z_total = 0
        if flag_14c2 != 0:
            vz_in = 512
            flag_14c2 = 0
        else:
            vz_in = abs(vz)
        vz = (vz_in * rest_v) // 256

print("-" * 80)
print(f"Total frames: {2715 - 2685}, Fallos: {fallos}")
if fallos == 0:
    print("PARIDAD 100.0% BIT A BIT CONFIRMADA EN VUELO Y REBOTE DEL SAQUE")
