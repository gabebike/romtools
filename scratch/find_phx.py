rom_data = open(r"R:\win\Smash Tennis (Europe).sfc", "rb").read()

def pc_offset(bank, addr):
    return (bank * 0x8000) + (addr - 0x8000)

start = pc_offset(1, 0xB300)
data = rom_data[start:start+0x100]

# Search for DA (PHX)
for i, b in enumerate(data):
    if b == 0xDA:
        addr = 0xB300 + i
        print(f"PHX (DA) at ${addr:04X}")
