rom_data = open(r"R:\win\Smash Tennis (Europe).sfc", "rb").read()

# Let's search for JSL / JSR routines that are frequently called from game logic
# Let's check calls in Bank 01 ($8000..$FFFF)
call_targets = {}
for i in range(0x8000, 0x10000 - 3):
    if rom_data[i] == 0x20: # JSR abs
        target = rom_data[i+1] | (rom_data[i+2] << 8)
        call_targets[target] = call_targets.get(target, 0) + 1
    elif rom_data[i] == 0x22: # JSL long
        target = rom_data[i+1] | (rom_data[i+2] << 8)
        bank = rom_data[i+3]
        key = (bank << 16) | target
        call_targets[key] = call_targets.get(key, 0) + 1

# Find the most called subroutines
top_calls = sorted(call_targets.items(), key=lambda x: x[1], reverse=True)[:25]
print("Top subrutinas más llamadas en banco 01:")
for target, count in top_calls:
    if isinstance(target, int) and target > 0x10000:
        b = target >> 16
        a = target & 0xFFFF
        print(f"  JSL ${b:02X}:{a:04X} -> {count} llamadas")
    else:
        print(f"  JSR ${target:04X} -> {count} llamadas")
