import sys
import struct
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

wram_path = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica\wram.bin")
oam_path = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica\oam.bin")

data_w = wram_path.read_bytes()
data_o = oam_path.read_bytes()

paso_w = 4 + 8192
paso_o = 4 + 544
n = len(data_w) // paso_w
print(f"Total frames en volcado: {n}")

out_csv = Path(r"R:\Documents\Proyecto predeterminado\romtools\salida\traza_rally_1200.csv")
out_csv.parent.mkdir(parents=True, exist_ok=True)

def get_s16(b, off):
    return struct.unpack_from("<h", b, off)[0]

def get_u16(b, off):
    return struct.unpack_from("<H", b, off)[0]

def get_u8(b, off):
    return b[off]

lineas = ["frame,bx_px,bx_sub,by_px,by_sub,bz_px,bz_sub,vx,vy,vz,p1_x,p1_y,p2_x,p2_y,oam_bx,oam_by,oam_btile,oam_sx,oam_sy"]

# Jugador 1 (cerca) suele estar indexado en Y=0x00 ($1000..$1090)
# Jugador 2 (lejos) suele estar en Y=0x30 o Y=0x40 ($1030..$10D0)
for i in range(n):
    off_w = i * paso_w
    off_o = i * paso_o
    
    fr = struct.unpack_from("<I", data_w, off_w)[0]
    w = data_w[off_w + 4 : off_w + 4 + 8192]
    o = data_o[off_o + 4 : off_o + 4 + 544]
    
    # Pelota en WRAM
    bx_sub = get_u8(w, 0x142A)
    bx_px = get_u8(w, 0x142B)
    by_sub = get_u8(w, 0x142E)
    by_px = get_u8(w, 0x142F)
    bz_sub = get_u8(w, 0x1432)
    bz_px = get_u8(w, 0x1433)
    
    vx = get_s16(w, 0x141E)
    vy = get_s16(w, 0x1422)
    vz = get_s16(w, 0x1426)
    
    # Jugadores en WRAM ($102B / $102F es X/Y del jugador 1)
    p1_x = get_u8(w, 0x102B)
    p1_y = get_u8(w, 0x102F)
    p2_x = get_u8(w, 0x102B + 0x30)
    p2_y = get_u8(w, 0x102F + 0x30)
    
    # OAM Sprite de la pelota (habitualmente objeto 9 o indexado con tile $80/$81/$82)
    # Busquemos en OAM los objetos con tiles $80..$83
    oam_bx, oam_by, oam_btile = 0, 0, 0
    oam_sx, oam_sy = 0, 0
    for obj_idx in range(128):
        obj_off = obj_idx * 4
        x = o[obj_off]
        y = o[obj_off + 1]
        tile = o[obj_off + 2]
        attr = o[obj_off + 3]
        if tile in (0x80, 0x81, 0x82):
            oam_bx, oam_by, oam_btile = x, y, tile
        elif tile == 0x83:
            oam_sx, oam_sy = x, y
            
    lineas.append(f"{fr},{bx_px},{bx_sub},{by_px},{by_sub},{bz_px},{bz_sub},{vx},{vy},{vz},{p1_x},{p1_y},{p2_x},{p2_y},{oam_bx},{oam_by},{oam_btile},{oam_sx},{oam_sy}")

out_csv.write_text("\n".join(lineas), encoding="utf-8")
print(f"Traza exportada exitosamente: {len(lineas)-1} frames en {out_csv}")
