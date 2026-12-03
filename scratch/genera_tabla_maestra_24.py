rom_path = r'R:\win\Smash Tennis (Europe).sfc'
with open(rom_path, 'rb') as f:
    rom = f.read()

print("=== TABLA MAESTRA EXACTA DE LOS 24 GOLPES DEL ROM ($01:8601..$01:865D) ===")
print("ID | Familia / Golpe  | Spd | Vz_raw | Vz_subpx | G1 (subpx) | G2 (subpx) | Vz (m/s) | G1 (m/s2) | G2 (m/s2)")
print("-" * 95)

nombres = [
    "SENSYU FORE-A", "SENSYU FORE-B", "SENSYU BACK-A", "SENSYU BACK-B",
    "KYOUTUU FORE-A", "KYOUTUU FORE-B", "KYOUTUU BACK-A", "KYOUTUU BACK-B",
    "VOLLEY(L) FORE-A", "VOLLEY(L) FORE-B", "VOLLEY(L) BACK-A", "VOLLEY(L) BACK-B",
    "L-VOLLEY FORE-A", "L-VOLLEY FORE-B", "L-VOLLEY BACK-A", "L-VOLLEY BACK-B",
    "H-VOLLEY FORE-A", "H-VOLLEY FORE-B", "H-VOLLEY BACK-A", "H-VOLLEY BACK-B",
    "SMASH A", "SMASH B",
    "SERVICE A", "SERVICE B"
]

tabla_datos = []
# Mapeo de offsets de ROM según la tabla de salto $01:B061
# Saltos directos a las entradas de datos en $86xx:
# Sensyu: 0x8601, 0x8605, 0x8609, 0x860D
# Kyoutuu: 0x8611, 0x8615, 0x8621, 0x8625
# Volley(L): 0x8631, 0x8635, 0x8639, 0x863D
# L-Volley: 0x8641, 0x8645, 0x8649, 0x8655
# H-Volley: 0x8659, 0x865D, 0x8661, 0x8679
# Smash: 0x8685, 0x868D
# Service: 0x86A5, 0x86AD
offsets = [
    0x008601, 0x008605, 0x008609, 0x00860D,
    0x008611, 0x008615, 0x008621, 0x008625,
    0x008631, 0x008635, 0x008639, 0x00863D,
    0x008641, 0x008645, 0x008649, 0x008655,
    0x008659, 0x00865D, 0x008661, 0x008679,
    0x008685, 0x00868D,
    0x0086A5, 0x0086AD
]

for i, addr in enumerate(offsets):
    spd = rom[addr]
    vz_raw = rom[addr + 1]
    vz_s = vz_raw if vz_raw < 128 else vz_raw - 256
    vz_sub = vz_s * 16 # Routine shifts left 4 bits: * 16
    g1 = rom[addr + 2]
    g2 = rom[addr + 3]
    
    # Conversión física a escala de metros y segundos
    # 22.72 px/m, 60 fps -> 1 px/frame = 2.6408 m/s
    vz_ms = (vz_sub / 256.0) * (60.0 / 22.72)
    g1_ms2 = (g1 / 256.0) * (3600.0 / 22.72)
    g2_ms2 = (g2 / 256.0) * (3600.0 / 22.72)
    
    print(f"{i:2d} | {nombres[i]:<17} | {spd:3d} | {vz_s:+6d} | {vz_sub:+8d} | {g1:10d} | {g2:10d} | {vz_ms:+8.3f} | {g1_ms2:9.2f} | {g2_ms2:9.2f}")
