"""Histograma el byte de llamada de traza2.bin (1093 B/registro: 4 frame +
1088 WRAM + 1 llamada) y lo cruza con los botes para ver qué rutina del
árbitro se dispara en cada bote."""
from pathlib import Path

TRAZA = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin").read_bytes()
REG = 1093
n = len(TRAZA) // REG
print(f"registros: {n}")

hist = {}
frames_con_llamada = []
for i in range(n):
    off = i * REG
    frame = int.from_bytes(TRAZA[off:off + 4], "little")
    llamada = TRAZA[off + 1092]
    hist[llamada] = hist.get(llamada, 0) + 1
    if llamada:
        frames_con_llamada.append((frame, llamada))

print("histograma byte llamada:")
for k in sorted(hist):
    print(f"  {k:3d} (0x{k:02X}): {hist[k]}")

print(f"\nframes con llamada != 0: {len(frames_con_llamada)}")
for f, l in frames_con_llamada[:60]:
    print(f"  frame {f} llamada {l}")
