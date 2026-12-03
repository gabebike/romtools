-- ============================================================================
-- SONDA DE VALIDACION EN VIVO: OAM + WRAM BALON + IMPACTOS DE RAQUETA
-- Target: Super Family Tennis / Smash Tennis (SNES - Namco 1993)
-- Emulador: Mesen 2 (API Lua v2)
-- Salida: R:\Documents\Proyecto predeterminado\romtools\extraidos\sonda_impactos_oam.jsonl
-- ============================================================================

local OUTPUT_PATH = "R:\\Documents\\Proyecto predeterminado\\romtools\\extraidos\\sonda_impactos_oam.jsonl"
local LOG_PATH    = "R:\\Documents\\Proyecto predeterminado\\romtools\\extraidos\\sonda_log.txt"

-- Direcciones WRAM confirmadas (Banco $7E / Espejo $00)
local ADDR_BALL_X       = 0x7E102A -- 24-bit fixed point (3 bytes: sub, low, high)
local ADDR_BALL_Y       = 0x7E102E -- 24-bit fixed point (3 bytes: sub, low, high)
local ADDR_BALL_PROJ_X  = 0x7E142B -- Proyeccion intermedia X (2 bytes)
local ADDR_BALL_PROJ_Y  = 0x7E142F -- Proyeccion intermedia Y (2 bytes)
local ADDR_BALL_Z       = 0x7E1432 -- Altura Z 24-bit (byte medio = elevacion pantalla)
local ADDR_BALL_SCR_X   = 0x7E1436 -- Coordenada pantalla X (2 bytes)
local ADDR_BALL_SCR_Y   = 0x7E1438 -- Coordenada pantalla Y (2 bytes)
local ADDR_BALL_GRAV    = 0x7E1426 -- Acumulador gravedad / recarga (2 bytes)
local ADDR_JOYPAD_1     = 0x7E0018 -- Lectura procesada Joypad 1

-- Estado previo para deteccion automatica de eventos de impacto y rebote
local prev_ball_y = nil
local prev_dy     = 0
local prev_z      = nil
local prev_dz     = 0
local capture_window_frames = 0 -- Graba N frames post-impacto para capturar toda la secuencia de swing
local total_recorded = 0
local frames = 0

-- Navegacion automatica para modo testrunner (Com vs Com)
local pulsaciones = {
  { 700, 720, "start", "titulo -> menu" },
  { 950, 970, "start", "Exhibition" },
  { 1150, 1165, "down", "GAME SELECT: bajar 1" },
  { 1180, 1195, "down", "GAME SELECT: bajar 2 -> Com vs Com" },
}
local ADAPTA_DESDE, ADAPTA_HASTA, ADAPTA_PASO = 1250, 7050, 150
local ADAPTA_TOPE = 12
local adaptas = 0
local adaptado = false
local ventana_adapta = nil

local log_file = io.open(LOG_PATH, "w")
local function log_msg(msg)
    if log_file then
        log_file:write(msg .. "\n")
        log_file:flush()
    end
    print(msg)
end

-- Inicializar archivo de salida
local file = io.open(OUTPUT_PATH, "w")
if not file then
    emu.displayMessage("ERROR", "No se pudo abrir ruta de salida: " .. OUTPUT_PATH)
    log_msg("ERROR: No se pudo abrir: " .. OUTPUT_PATH)
    return
end
log_msg("Sonda iniciada. Grabando en " .. OUTPUT_PATH)

local function en_encuesta()
  for _, p in ipairs(pulsaciones) do
    if frames >= p[1] and frames <= p[2] then
      pcall(function() emu.setInput({ [p[3]] = true }, 0) end)
      if frames == p[1] then
        log_msg("PULSA " .. p[3] .. " frame=" .. frames .. " motivo=" .. p[4])
      end
      return
    end
  end
  if ventana_adapta and frames >= ventana_adapta[1] and frames <= ventana_adapta[2] then
    pcall(function() emu.setInput({ ["start"] = true }, 0) end)
    if frames == ventana_adapta[1] then
      log_msg("PULSA start frame=" .. frames .. " motivo=adaptativo menu")
    end
    return
  end
  pcall(function() emu.setInput({}, 0) end)
end

local function adaptativo()
  if adaptado or frames < ADAPTA_DESDE or frames > ADAPTA_HASTA then return end
  if (frames - ADAPTA_DESDE) % ADAPTA_PASO ~= 0 then return end
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" then return end
  local tam = #png
  if tam >= 20000 and adaptas < ADAPTA_TOPE then
    adaptas = adaptas + 1
    ventana_adapta = { frames + 1, frames + 21 }
    log_msg(string.format("adaptativo frame=%d tam=%d (menu) -> aprieta (%d)", frames, tam, adaptas))
  elseif tam >= 3000 then
    adaptado = true
    ventana_adapta = nil
    log_msg(string.format("adaptativo frame=%d tam=%d (pantalla de juego) -> navegacion terminada", frames, tam))
  end
end

-- Lectura auxiliar de 24 bits (little-endian) en WRAM
local function read_u24(addr)
    local b0 = emu.read(addr, emu.memType.snesMemory)
    local b1 = emu.read(addr + 1, emu.memType.snesMemory)
    local b2 = emu.read(addr + 2, emu.memType.snesMemory)
    return b0 | (b1 << 8) | (b2 << 16)
end

local function read_s24(addr)
    local val = read_u24(addr)
    if val >= 0x800000 then
        val = val - 0x1000000
    end
    return val
end

local function read_u16(addr)
    local b0 = emu.read(addr, emu.memType.snesMemory)
    local b1 = emu.read(addr + 1, emu.memType.snesMemory)
    return b0 | (b1 << 8)
end

local function read_s16(addr)
    local val = read_u16(addr)
    if val >= 0x8000 then
        val = val - 0x10000
    end
    return val
end

-- Decodifica la tabla OAM completa (512 bytes tabla baja + 32 bytes tabla alta)
local function dump_oam_sprites()
    local sprites = {}
    for i = 0, 127 do
        local base = i * 4
        local x_low = emu.read(base + 0, emu.memType.snesSpriteRam)
        local y     = emu.read(base + 1, emu.memType.snesSpriteRam)
        local tile  = emu.read(base + 2, emu.memType.snesSpriteRam)
        local attr  = emu.read(base + 3, emu.memType.snesSpriteRam)

        -- Extraer bits de la tabla alta ($0200-$021F)
        local high_byte = emu.read(0x200 + (i >> 2), emu.memType.snesSpriteRam)
        local shift = (i & 3) * 2
        local x_msb = (high_byte >> shift) & 1
        local size_bit = (high_byte >> (shift + 1)) & 1

        -- Reconstruir X con signo (9 bits)
        local x = x_low | (x_msb << 8)
        if x >= 256 then
            x = x - 512
        end

        -- Filtrar sprites ocultos fuera de pantalla (Y >= 224 y Y < 240)
        if not (y >= 224 and y < 240) then
            local tile_page = attr & 0x01
            local palette   = (attr >> 1) & 0x07
            local priority  = (attr >> 4) & 0x03
            local flip_h    = ((attr >> 6) & 0x01) == 1
            local flip_v    = ((attr >> 7) & 0x01) == 1

            table.insert(sprites, string.format(
                '{"id":%d,"x":%d,"y":%d,"tile":%d,"page":%d,"pal":%d,"prio":%d,"fh":%s,"fv":%s,"sz":%d}',
                i, x, y, tile, tile_page, palette, priority,
                tostring(flip_h), tostring(flip_v), size_bit
            ))
        end
    end
    return "[" .. table.concat(sprites, ",") .. "]"
end

-- Callback principal al finalizar cada frame (post-VBlank / OAM DMA completado)
local function on_end_frame()
    frames = frames + 1
    local frame = frames
    local st = emu.getState()
    if st and st["frameCount"] then
        frame = tonumber(st["frameCount"]) or frames
    end

    adaptativo()

    -- Leer estado balistico en WRAM
    local bx_24 = read_s24(ADDR_BALL_X)
    local by_24 = read_s24(ADDR_BALL_Y)
    local bz_24 = read_u24(ADDR_BALL_Z)
    local z_px  = (bz_24 >> 8) & 0xFF -- Byte medio = altura en pantalla

    local proj_x = read_s16(ADDR_BALL_PROJ_X)
    local proj_y = read_s16(ADDR_BALL_PROJ_Y)
    local scr_x  = read_s16(ADDR_BALL_SCR_X)
    local scr_y  = read_s16(ADDR_BALL_SCR_Y)
    local grav   = read_s16(ADDR_BALL_GRAV)

    local dy = 0
    local dz = 0
    if prev_ball_y ~= nil then
        dy = by_24 - prev_ball_y
        dz = bz_24 - prev_z
    end

    -- Deteccion de eventos clave:
    -- 1) IMPACTO DE RAQUETA: Inversion brusca del vector longitudinal Y (dy cambia de signo con Z > 0)
    local is_racket_hit = false
    if prev_ball_y ~= nil and prev_dy ~= 0 and dy ~= 0 then
        if (prev_dy > 0 and dy < 0) or (prev_dy < 0 and dy > 0) then
            is_racket_hit = true
            capture_window_frames = 12 -- Captura los 12 frames siguientes del follow-through
        end
    end

    -- 2) REBOTE EN PISTA: Z llega a 0 e invierte velocidad vertical dz
    local is_bounce = false
    if prev_z ~= nil and prev_dz < 0 and dz > 0 and z_px <= 2 then
        is_bounce = true
    end

    -- Overlay visual en pantalla de Mesen 2 para monitoreo en vivo
    pcall(function()
        emu.drawString(8, 8, string.format("FRM:%d | Z:%dpx | GRAV:%d", frame, z_px, grav), 0x00FF00, 0x80000000)
        emu.drawString(8, 18, string.format("POS24: X=%d Y=%d", bx_24 >> 8, by_24 >> 8), 0xFFFFFF, 0x80000000)
        if is_racket_hit then
            emu.drawString(8, 28, ">>> HIT RAQUETA DETECTADO <<<", 0xFF3333, 0x80000000)
        elseif is_bounce then
            emu.drawString(8, 28, ">>> REBOTE EN PISTA <<<", 0x33CCFF, 0x80000000)
        end
    end)

    -- Guardar traza completa cuando ocurre un impacto, rebote o dentro de la ventana de swing
    if is_racket_hit or is_bounce or capture_window_frames > 0 then
        local event_type = is_racket_hit and "RACKET_HIT" or (is_bounce and "COURT_BOUNCE" or "SWING_FOLLOW")
        local oam_json = dump_oam_sprites()

        local record = string.format(
            '{"frame":%d,"event":"%s","ball":{"x24":%d,"y24":%d,"z24":%d,"z_px":%d,"dy":%d,"dz":%d,"proj_x":%d,"proj_y":%d,"scr_x":%d,"scr_y":%d,"grav":%d},"oam":%s}\n',
            frame, event_type, bx_24, by_24, bz_24, z_px, dy, dz, proj_x, proj_y, scr_x, scr_y, grav, oam_json
        )
        file:write(record)
        file:flush()
        total_recorded = total_recorded + 1

        if is_racket_hit or is_bounce then
            log_msg(string.format("EVENTO %s frame=%d z=%d y24=%d dy=%d (total_rec=%d)", event_type, frame, z_px, by_24, dy, total_recorded))
        end

        if capture_window_frames > 0 then
            capture_window_frames = capture_window_frames - 1
        end
    end

    if frames % 500 == 0 then
        log_msg(string.format("Frame %d alcanzado (adaptado=%s, eventos=%d)", frames, tostring(adaptado), total_recorded))
    end

    -- Criterio de finalizacion: suficientes eventos o 5500 frames
    if total_recorded >= 120 or frames >= 5500 then
        log_msg(string.format("Finalizando sonda: frames=%d, total_rec=%d", frames, total_recorded))
        if file then file:close(); file = nil end
        if log_file then log_file:close(); log_file = nil end
        emu.stop()
        return
    end

    prev_ball_y = by_24
    prev_dy     = dy
    prev_z      = bz_24
    prev_dz     = dz
end

-- Registrar eventos en el ciclo de vida de Mesen 2
emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)
emu.addEventCallback(on_end_frame, emu.eventType.endFrame)
emu.addEventCallback(function()
    log_msg("scriptEnded invocado")
    if file then file:close(); file = nil end
    if log_file then log_file:close(); log_file = nil end
end, emu.eventType.scriptEnded)

emu.displayMessage("SONDA ACTIVA", "Grabando impactos OAM/WRAM en sonda_impactos_oam.jsonl")
