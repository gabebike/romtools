-- ============================================================================
-- SMASH TENNIS: VOLCADO DE PROYECCIÓN 1:1, HDMA Y OAM (256x224)
-- ============================================================================
-- Tecla disparadora: Presiona 'D' (o ejecuta un frame paso a paso) para volcar.
-- Compatible con: Mesen 2, BizHawk y Snes9x
-- ============================================================================

-- Detección de ruta base (soporta unidades R:, K: o directorio actual)
local function resolver_directorio_salida()
    local rutas = {
        "R:/Documents/Proyecto predeterminado/romtools/",
        "K:/Documents/Proyecto predeterminado/romtools/",
        "M:/win/antigravity/romtools/",
        "./romtools/",
        "./"
    }
    for _, dir in ipairs(rutas) do
        local test_file = io.open(dir .. "HALLAZGOS.md", "r")
        if test_file then
            test_file:close()
            return dir
        end
    end
    return "./"
end

local BASE_DIR = resolver_directorio_salida()
local OUTPUT_JSON = BASE_DIR .. "volcado_proyeccion.json"
local OUTPUT_CSV  = BASE_DIR .. "hdma_scanlines.csv"

-- Detección de API de emulador (Mesen 2, BizHawk, Snes9x)
local is_mesen   = (emu ~= nil and emu.getState ~= nil)
local is_bizhawk = (memory ~= nil and memory.readbyte ~= nil and event ~= nil)
local is_snes9x  = (memory ~= nil and memory.readbyte ~= nil and snes9x ~= nil)

local function read_u8(addr)
    if is_mesen then
        -- Mapeo universal Mesen 2
        local b = (addr >> 16) & 0xFF
        local o = addr & 0xFFFF
        if b == 0x7E or b == 0x7F then
            return emu.read(addr - 0x7E0000, emu.memType.snesWram)
        else
            return emu.read(addr, emu.memType.cpuBus)
        end
    elseif is_bizhawk then
        return memory.readbyte(addr, "System Bus")
    else
        return memory.readbyte(addr)
    end
end

local function read_s8(addr)
    local v = read_u8(addr)
    return (v >= 128) and (v - 256) or v
end

local function read_u16(addr)
    local l = read_u8(addr)
    local h = read_u8(addr + 1)
    return l + (h * 256)
end

local function read_s16(addr)
    local v = read_u16(addr)
    return (v >= 32768) and (v - 65536) or v
end

-- Estructura para registrar los valores HDMA scanline por scanline durante el frame
local scanline_data = {}

local function reset_scanline_buffer()
    scanline_data = {}
    for line = 0, 223 do
        scanline_data[line] = {
            line = line,
            m7a = 0, m7b = 0, m7c = 0, m7d = 0,
            m7x = 0, m7y = 0,
            bg1_h = 0, bg1_v = 0,
            bg2_h = 0, bg2_v = 0
        }
    end
end

-- Captura de registros PPU por scanline (Llamar en cada H-Blank / Scanline hook si está soportado)
local function sample_scanline(line)
    if line >= 0 and line <= 223 then
        -- Lectura directa de registros PPU Mode 7 / Scroll mapeados en bus B o memoria sombra WRAM
        -- En SNES: M7A=0x211B, M7B=0x211C, M7C=0x211D, M7D=0x211E, M7X=0x211F, M7Y=0x2120
        -- BG1HOFS=0x210D, BG1VOFS=0x210E, BG2HOFS=0x210F, BG2VOFS=0x2110
        scanline_data[line].m7a   = read_s16(0x211B)
        scanline_data[line].m7b   = read_s16(0x211C)
        scanline_data[line].m7c   = read_s16(0x211D)
        scanline_data[line].m7d   = read_s16(0x211E)
        scanline_data[line].m7x   = read_s16(0x211F)
        scanline_data[line].m7y   = read_s16(0x2120)
        scanline_data[line].bg1_h = read_u16(0x210D)
        scanline_data[line].bg1_v = read_u16(0x210E)
        scanline_data[line].bg2_h = read_u16(0x210F)
        scanline_data[line].bg2_v = read_u16(0x2110)
    end
end

-- Volcado completo al presionar el gatillo
local function dump_all()
    print("[ROMTOOLS] Volcando estado de proyeccion, HDMA y OAM...")

    -- 1. Canales HDMA activos ($420C)
    local hdma_en = read_u8(0x420C)
    local screen_mode = read_u8(0x2105) % 8 -- Bits 0-2 = Modo PPU (Mode 7 = 7)

    -- 2. Volcado de OAM (512 bytes de datos primarios + 32 bytes de bits altos)
    -- En Smash Tennis, el juego mantiene el buffer sombra principal en WRAM $7E:2000-$7E:221F
    -- ($7E:2000 tabla baja, $7E:2200 tabla alta de 32 bytes) antes de enviarlo por DMA.
    local sprites = {}
    local oam_wram_base = 0x7E2000
    local oam_wram_hi   = 0x7E2200

    -- Si la WRAM en $7E:2000 está vacía, fallback a $7E:0800 o dominio directo
    if read_u8(oam_wram_base) == 0 and read_u8(oam_wram_base + 1) == 0 and read_u8(0x7E0800) ~= 0 then
        oam_wram_base = 0x7E0800
        oam_wram_hi   = 0x7E0A00
    end

    for i = 0, 127 do
        local x, y, tile, attr, size_bit, high_x
        if is_bizhawk and memory.getcurrentmemorydomain and memory.getcurrentmemorydomain() then
            -- Lectura directa de dominio "OAM" en BizHawk si está disponible
            x    = memory.readbyte(i * 4, "OAM")
            y    = memory.readbyte(i * 4 + 1, "OAM")
            tile = memory.readbyte(i * 4 + 2, "OAM")
            attr = memory.readbyte(i * 4 + 3, "OAM")

            local hi_byte = memory.readbyte(512 + math.floor(i / 4), "OAM")
            local shift = (i % 4) * 2
            high_x   = (hi_byte >> shift) & 1
            size_bit = (hi_byte >> (shift + 1)) & 1
        else
            -- Mesen 2, Snes9x o lectura de buffer sombra WRAM verificado ($7E:2000)
            x    = read_u8(oam_wram_base + i * 4)
            y    = read_u8(oam_wram_base + i * 4 + 1)
            tile = read_u8(oam_wram_base + i * 4 + 2)
            attr = read_u8(oam_wram_base + i * 4 + 3)

            local hi_byte = read_u8(oam_wram_hi + math.floor(i / 4))
            local shift = (i % 4) * 2
            high_x   = (hi_byte >> shift) & 1
            size_bit = (hi_byte >> (shift + 1)) & 1
        end

        local final_x = x + (high_x * 256)
        if final_x >= 256 then final_x = final_x - 512 end -- Coordenada con signo (-256 a 255)

        -- Extraer atributos
        local paleta = (attr >> 1) & 0x07
        local prioridad = (attr >> 4) & 0x03
        local hflip = (attr >> 6) & 0x01
        local vflip = (attr >> 7) & 0x01
        local name_table = attr & 0x01

        -- Solo guardar sprites visibles en pantalla
        if y < 224 and final_x > -32 and final_x < 256 then
            table.insert(sprites, {
                id = i,
                x = final_x,
                y = y,
                tile = tile + (name_table * 256),
                pal = paleta,
                prio = prioridad,
                hflip = hflip,
                vflip = vflip,
                large = size_bit
            })
        end
    end

    -- 3. Exportar CSV de Scanlines HDMA
    local f_csv = io.open(OUTPUT_CSV, "w")
    if f_csv then
        f_csv:write("scanline,m7a,m7b,m7c,m7d,m7x,m7y,bg1_h,bg1_v,bg2_h,bg2_v\n")
        for line = 0, 223 do
            local d = scanline_data[line] or {m7a=0, m7b=0, m7c=0, m7d=0, m7x=0, m7y=0, bg1_h=0, bg1_v=0, bg2_h=0, bg2_v=0}
            f_csv:write(string.format("%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d\n",
                line, d.m7a, d.m7b, d.m7c, d.m7d, d.m7x, d.m7y, d.bg1_h, d.bg1_v, d.bg2_h, d.bg2_v))
        end
        f_csv:close()
        print("[ROMTOOLS] Guardado CSV: " .. OUTPUT_CSV)
    else
        print("[ROMTOOLS] ERROR: No se pudo abrir para escritura: " .. OUTPUT_CSV)
    end

    -- 4. Exportar JSON consolidado
    local f_json = io.open(OUTPUT_JSON, "w")
    if f_json then
        f_json:write("{\n")
        f_json:write(string.format('  "ppu_mode": %d,\n', screen_mode))
        f_json:write(string.format('  "hdma_enabled_mask": "0x%02X",\n', hdma_en))
        f_json:write('  "sprites_visibles": [\n')
        for idx, s in ipairs(sprites) do
            local sep = (idx == #sprites) and "" or ","
            f_json:write(string.format('    {"id": %d, "x": %d, "y": %d, "tile": %d, "pal": %d, "prio": %d, "hflip": %d, "vflip": %d, "large": %d}%s\n',
                s.id, s.x, s.y, s.tile, s.pal, s.prio, s.hflip, s.vflip, s.large, sep))
        end
        f_json:write('  ]\n')
        f_json:write("}\n")
        f_json:close()
        print("[ROMTOOLS] Guardado JSON: " .. OUTPUT_JSON)
    else
        print("[ROMTOOLS] ERROR: No se pudo abrir para escritura: " .. OUTPUT_JSON)
    end
end

-- ============================================================================
-- BUCLE PRINCIPAL DE HOOKS
-- ============================================================================
reset_scanline_buffer()

if is_mesen then
    -- Soporte para Mesen 2
    emu.addEventCallback(function()
        local input_state = emu.getInput(0)
        -- Si presiona D en teclado o en mando
        if emu.isKeyPressed and emu.isKeyPressed("D") then
            dump_all()
        end
        reset_scanline_buffer()
    end, emu.eventType.endFrame)

    emu.addEventCallback(function()
        local line = emu.getState()["ppu.scanline"] or 0
        sample_scanline(line)
    end, emu.eventType.scanline)
    print("[ROMTOOLS] volcado_proyeccion.lua cargado en Mesen 2. Presiona 'D' para volcar.")

elseif is_bizhawk then
    -- Soporte para BizHawk
    event.onframeend(function()
        local pad = input.get()
        if pad["D"] or pad["d"] then
            dump_all()
        end
        reset_scanline_buffer()
    end)
    print("[ROMTOOLS] volcado_proyeccion.lua cargado en BizHawk. Presiona 'D' para volcar.")

else
    -- Loop para Snes9x
    print("[ROMTOOLS] volcado_proyeccion.lua ejecutandose en Snes9x. Presiona 'D' para volcar.")
    while true do
        local keys = input.get()
        if keys["D"] or keys["d"] then
            dump_all()
        end
        snes9x.frameadvance()
    end
end
