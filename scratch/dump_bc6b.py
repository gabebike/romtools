rom = open(r"R:\win\Smash Tennis (Europe).sfc", "rb").read()

start = 0x0BC6B
data = rom[start:start+30]

print("Tabla de retrasos base de reacción en $01:BC6B:")
for i in range(0, len(data), 2):
    val = data[i] | (data[i+1] << 8)
    print(f"  Entrada {i//2}: {val} frames (0x{val:04X})")
