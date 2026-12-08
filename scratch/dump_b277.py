from pathlib import Path

d = Path(r"R:\win\Smash Tennis (Europe).sfc").read_bytes()
print("B277 32 palabras:")
for i in range(32):
    w = d[0xB277 + 2 * i] | (d[0xB277 + 2 * i + 1] << 8)
    print(f"  {i:2d} ${w:04X} {w}")
print()
print("bytes B277..B2B7:")
print(d[0xB277:0xB2B7].hex(' '))
