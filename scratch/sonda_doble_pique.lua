-- sonda_doble_pique.lua - TRAZA VIVA DEL PUNTO Y DEL DOBLE PIQUE.
--
-- Objetivo: medir en la ROM
--   * cuando cambia el marcador ($0130/$0132 y copia $0180/$0182),
--   * que variable de estado lo decide ($1402, $014E, ...),
--   * cuantos piques hay antes y en que frame/pixel ocurre cada uno,
--   * donde esta la pelota y los jugadores en ese momento.
--
-- Por frame se vuelca una linea k=v de WRAM (facil de parsear en Python).
-- Ademas, callbacks de escritura registran los cambios de marcador y de
-- estado con el PC que los produce.
--
-- ARRANQUE:
--   Mesen.exe --testrunner romtools/scratch/sonda_doble_pique.lua "<rom>" --timeout=3600

local carpeta = emu.getScriptDataFolder()
local frames = 0
local capturando = false
local terminado = false
local adaptas = 0
local adaptado = false
local ventana_adapta = nil

local FRAME_FIN = 16500
local FRAME_LOG_DESDE = 2000

local function escribir(nombre, texto, modo)
  local h = io.open(carpeta .. "/" .. nombre, modo or "w")
  if h then h:write(texto); h:close(); return true end
  return false
end

local function ap(s)
  escribir("diario.txt", s .. "\n", "a")
  print(s)
end

local function u8(dir)
  return emu.read(dir, emu.memType.snesWorkRam)
end

local function u16(dir)
  return u8(dir) | (u8(dir + 1) << 8)
end

local function s16(dir)
  local v = u16(dir)
  if v >= 0x8000 then v = v - 0x10000 end
  return v
end

-- navegacion medida (traza_outs2 / sonda_b553)
local pulsaciones = {
  { 700, 720, "start", "titulo -> menu" },
  { 950, 970, "start", "Exhibition" },
  { 1150, 1165, "down", "GAME SELECT: bajar 1" },
  { 1180, 1195, "down", "GAME SELECT: bajar 2 -> Com vs Com" },
}
local ADAPTA_DESDE, ADAPTA_HASTA, ADAPTA_PASO = 1250, 7050, 150
local ADAPTA_TOPE = 12

local function en_encuesta()
  for _, p in ipairs(pulsaciones) do
    if frames >= p[1] and frames <= p[2] then
      pcall(function() emu.setInput({ [p[3]] = true }, 0) end)
      return
    end
  end
  if ventana_adapta and frames >= ventana_adapta[1] and frames <= ventana_adapta[2] then
    pcall(function() emu.setInput({ ["start"] = true }, 0) end)
    return
  end
  pcall(function() emu.setInput({}, 0) end)
end

local function adaptativo()
  if adaptado or capturando or frames < ADAPTA_DESDE or frames > ADAPTA_HASTA then return end
  if (frames - ADAPTA_DESDE) % ADAPTA_PASO ~= 0 then return end
  local f = tonumber(emu.getState()["frameCount"]) or 0
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" then return end
  local tam = #png
  if tam >= 20000 and adaptas < ADAPTA_TOPE then
    adaptas = adaptas + 1
    ventana_adapta = { frames + 1, frames + 21 }
  elseif tam >= 3000 then
    adaptado = true
    ventana_adapta = nil
    capturando = true
    ap("CAPTURA desde frame=" .. f)
  end
end

local function estado_compacto()
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0
  return string.format(
    "f=%d bz=%d bzf=%d bzh=%d bx=%d by=%d vx=%d vp=%d vz=%d"
    .. " s1402=%d c14e=%d c148=%d c14a=%d c14c=%d c150=%d"
    .. " p1470=%d p1472=%d p1476=%d"
    .. " s130=%d s132=%d s180=%d s182=%d"
    .. " p1st=%d p1x=%d p1z=%d p2st=%d p2x=%d p2z=%d"
    .. " id=%d idprev=%d g1=%d g2=%d"
    .. " scrx=%d scry=%d",
    f, u16(0x1432), u8(0x1432), u8(0x1433), u16(0x142A), u16(0x142E),
    s16(0x141E), s16(0x1422), s16(0x1426),
    u16(0x1402), u16(0x014E), u16(0x0148), u16(0x014A), u16(0x014C), u16(0x0150),
    u16(0x1470), u16(0x1472), u16(0x1476),
    u16(0x0130), u16(0x0132), u16(0x0180), u16(0x0182),
    u16(0x1002), u16(0x102B), u16(0x102F), u16(0x1102), u16(0x112B), u16(0x112F),
    u16(0x14B8), u16(0x14BA), u8(0x0128), u8(0x012A),
    u16(0x1436), u16(0x1438))
end

local function log_estado()
  if frames >= FRAME_LOG_DESDE and not terminado then
    escribir("estado.log", estado_compacto() .. "\n", "a")
  end
end

-- callbacks de escritura: marcador y estado de punto.
-- FIRMA REAL DE MESEN2 (ver traza_pelota.lua):
--   addMemoryCallback(fn, callbackType, INICIO, FIN, cpuType, memType)
-- y los argumentos se consumen del final hacia atras.
local function cb_escribe(addr, value, flags)
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0
  local pc = (tonumber(st["cpu.pc"]) or 0) & 0xFFFF
  escribir("eventos.log", string.format(
    "WR f=%d pc=%04X dir=%04X val=%04X\n",
    f, pc, addr, value & 0xFFFF), "a")
end

local objetivos = { 0x0130, 0x0132, 0x0134, 0x0136, 0x0180, 0x0182,
                    0x1402, 0x0148, 0x014A, 0x014C, 0x014E, 0x0150 }
for _, d in ipairs(objetivos) do
  local ok, err = pcall(function()
    emu.addMemoryCallback(cb_escribe, emu.callbackType.write,
      d, d, emu.cpuType.snes, emu.memType.snesWorkRam)
  end)
  if not ok then ap("ERR callback $" .. string.format("%04X", d) .. ": " .. tostring(err)) end
end

local function tick()
  if terminado then return false end
  frames = frames + 1
  en_encuesta()
  adaptativo()
  if capturando then log_estado() end
  if frames >= FRAME_FIN then
    terminado = true
    escribir("listo.txt", "fin frame=" .. frames .. "\n")
    ap("FIN frame=" .. frames)
    return false
  end
  return false
end

escribir("arrancado.txt", "sonda_doble_pique.lua\n")
escribir("eventos.log", "# escrituras a marcador/estado\n")
escribir("estado.log", "# estado por frame\n")
emu.addEventCallback(tick, emu.eventType.endFrame)
