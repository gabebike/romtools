-- traza_paridad_rally.lua
-- Extracción determinista 1:1 de WRAM y OAM para verificación bit a bit.
--
-- Uso en Mesen 2:
-- Mesen.exe --testrunner "R:\Documents\Proyecto predeterminado\romtools\traza_paridad_rally.lua" "R:\win\Smash Tennis (Europe).sfc" --timeout=600

local carpeta = emu.getScriptDataFolder()
local frames = 0
-- El fichero se abre AL CARGAR el script, no en un callback: el evento
-- start ha llegado a dispararse 3 veces en una misma sesion y cada
-- apertura "w" truncaba la traza entera.
local log_file = io.open(carpeta .. "/traza_rally_determinista.csv", "w")
if log_file then
  log_file:write("frame,ball_x_int,ball_x_sub,ball_y_int,ball_y_sub,ball_z_int,ball_z_sub,vx,vy,vz,g1,g2,shot_id,p1_x,p1_y,p1_anim,p2_x,p2_y,p2_anim,oam_bx,oam_by,oam_btile,oam_sx,oam_sy\n")
  log_file:flush()
  print("[traza_paridad_rally] fichero abierto en: " .. carpeta)
end

local function get_u8(addr)
  return emu.read(addr, emu.memType.snesMemory)
end

local function get_u16(addr)
  return emu.readWord(addr, emu.memType.snesMemory)
end

local function get_s16(addr)
  local v = get_u16(addr)
  if v >= 0x8000 then return v - 0x10000 end
  return v
end

-- Pulsaciones automáticas para iniciar Exhibition -> Com vs Com
local pulsaciones = {
  { 700, 720, "start", "titulo -> menu" },
  { 950, 970, "start", "Exhibition" },
  { 1150, 1165, "down", "GAME SELECT: bajar 1" },
  { 1180, 1195, "down", "GAME SELECT: bajar 2 -> Com vs Com" },
}

local function inputs_auto()
  for _, p in ipairs(pulsaciones) do
    if frames >= p[1] and frames <= p[2] then
      pcall(function() emu.setInput({ [p[3]] = true }, 0) end)
      return
    end
  end
  -- Aceptar opciones con Start / A cada 150 frames en menús de selección
  if frames >= 1250 and frames <= 2300 and (frames % 120 == 0) then
    pcall(function() emu.setInput({ ["start"] = true }, 0) end)
  end
end

local function on_frame()
  frames = frames + 1
  inputs_auto()

  -- latido: cada 600 frames se ve en stdout que el callback sigue vivo
  if frames % 600 == 0 then
    print(string.format("[traza_paridad_rally] vivo en frame %d", frames))
    if log_file then log_file:flush() end
  end

  -- Empezar a registrar cuando el partido arranca (frames >= 2350)
  if frames < 2350 then return end
  if not log_file then return end

  -- WRAM Pelota (24 bits: punto fijo 16.8 / 8.8)
  local bx_sub = get_u8(0x7E142A)
  local bx_int = get_u8(0x7E142B)
  local by_sub = get_u8(0x7E142E)
  local by_int = get_u8(0x7E142F)
  local bz_sub = get_u8(0x7E1432)
  local bz_int = get_u8(0x7E1433)

  local vx = get_s16(0x7E141E)
  local vy = get_s16(0x7E1422)
  local vz = get_s16(0x7E1426)
  local g1 = get_u16(0x7E0126)
  local g2 = get_u16(0x7E012A)

  local shot_id = get_u8(0x7E10B8)

  -- WRAM Tenistas (P1 y P2). Bloques de 48 bytes: P1 $1000, P2 $1030
  -- (HALLAZGOS 30.1). Estado en +0x02, x en +0x2A, y en +0x2E.
  local p1_x = get_s16(0x7E102A)
  local p1_y = get_s16(0x7E102E)
  local p1_anim = get_u16(0x7E1002)

  local p2_x = get_s16(0x7E105A)
  local p2_y = get_s16(0x7E105E)
  local p2_anim = get_u16(0x7E1032)

  -- OAM Buffer ($05A0 = Balón, $05A4 = Sombra)
  local oam_bx = get_u8(0x7E05A0)
  local oam_by = get_u8(0x7E05A1)
  local oam_btile = get_u8(0x7E05A2)
  local oam_sx = get_u8(0x7E05A4)
  local oam_sy = get_u8(0x7E05A5)

  log_file:write(string.format(
    "%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d\n",
    frames,
    bx_int, bx_sub,
    by_int, by_sub,
    bz_int, bz_sub,
    vx, vy, vz,
    g1, g2,
    shot_id,
    p1_x, p1_y, p1_anim,
    p2_x, p2_y, p2_anim,
    oam_bx, oam_by, oam_btile,
    oam_sx, oam_sy
  ))

  if frames % 500 == 0 then
    log_file:flush()
    print(string.format("[traza_paridad_rally] Frame %d registrado...", frames))
  end

  if frames >= 15000 then
    log_file:close()
    log_file = nil
    print("[traza_paridad_rally] Completada traza hasta frame 15000.")
  end
end

emu.addEventCallback(on_frame, emu.eventType.endFrame)
