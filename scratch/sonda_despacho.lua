-- sonda_despacho.lua - mide X, A y punteros en el despacho $B061.
--
-- Objetivo: aclarar por que con $10B8=6 el puntero que llega a $B35F es
-- $82EB (y no $8609).  Se registran:
--   JMP  en $01B046: X, Y, $10B8,Y, $14B8, $1074,Y y la palabra $B061+X
--   JSR  en $01B049: A (resultado del handler), X, Y
--   ENT  en $B35F:   A, Y, $10B8,Y, $14B8, $1074,Y
-- Se detiene tras TOPE golpes.

local carpeta = emu.getScriptDataFolder()
local frames = 0
local terminado = false
local n_hits = 0
local TOPE_HITS = 12
local FRAME_FIN = 6000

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
  if adaptado or frames < ADAPTA_DESDE or frames > ADAPTA_HASTA then return end
  if (frames - ADAPTA_DESDE) % ADAPTA_PASO ~= 0 then return end
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" then return end
  local tam = #png
  if tam >= 20000 and adaptas < ADAPTA_TOPE then
    adaptas = adaptas + 1
    ventana_adapta = { frames + 1, frames + 21 }
  elseif tam >= 3000 then
    adaptado = true
    ventana_adapta = nil
  end
end

local function cb_jmp(addr, value, flags)
  if terminado then return end
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0
  if f < 2149 then return end
  local x = (tonumber(st["cpu.x"]) or 0) & 0xFFFF
  local y = (tonumber(st["cpu.y"]) or 0) & 0xFFFF
  local tabla = u16(0xB061 + x)
  escribir("despacho.log", string.format(
    "JMP f=%d X=%04X Y=%03X t=%04X 10B8=%u 14B8=%04X 1074=%04X\n",
    f, x, y, tabla, u16(0x10B8 + y), u16(0x14B8), u16(0x1074 + y)), "a")
end

local function cb_jsr(addr, value, flags)
  if terminado then return end
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0
  if f < 2149 then return end
  local a = (tonumber(st["cpu.a"]) or 0) & 0xFFFF
  local x = (tonumber(st["cpu.x"]) or 0) & 0xFFFF
  local y = (tonumber(st["cpu.y"]) or 0) & 0xFFFF
  escribir("despacho.log", string.format(
    "JSR f=%d A=%04X X=%04X Y=%03X\n", f, a, x, y), "a")
end

local function cb_ent(addr, value, flags)
  if terminado then return end
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0
  if f < 2149 then return end
  local a = (tonumber(st["cpu.a"]) or 0) & 0xFFFF
  local y = (tonumber(st["cpu.y"]) or 0) & 0xFFFF
  escribir("despacho.log", string.format(
    "ENT f=%d A=%04X Y=%03X 10B8=%u 14B8=%04X 1074=%04X p0=%u p1=%u p2=%u p3=%u\n",
    f, a, y, u16(0x10B8 + y), u16(0x14B8), u16(0x1074 + y),
    u8(a), u8(a + 1), u8(a + 2), u8(a + 3)), "a")
  n_hits = n_hits + 1
  if n_hits >= TOPE_HITS then
    terminado = true
    escribir("listo.txt", "hits=" .. n_hits .. "\n")
    ap("LISTO hits=" .. n_hits)
  end
end

local ok, err = pcall(function()
  emu.addMemoryCallback(cb_jmp, emu.callbackType.exec, 0x81B046, 0x81B046,
    emu.cpuType.snes, emu.memType.snesMemory)
  emu.addMemoryCallback(cb_jsr, emu.callbackType.exec, 0x81B049, 0x81B049,
    emu.cpuType.snes, emu.memType.snesMemory)
  emu.addMemoryCallback(cb_ent, emu.callbackType.exec, 0x81B35F, 0x81B35F,
    emu.cpuType.snes, emu.memType.snesMemory)
end)
if not ok then ap("ERROR callbacks: " .. tostring(err)) end

local function tick()
  if terminado then return false end
  frames = frames + 1
  en_encuesta()
  adaptativo()
  if frames >= FRAME_FIN then
    terminado = true
    escribir("listo.txt", "fin frame=" .. frames .. " hits=" .. n_hits .. "\n")
    ap("FIN frame=" .. frames .. " hits=" .. n_hits)
    return false
  end
  return false
end

escribir("arrancado.txt", "sonda_despacho.lua\n")
emu.addEventCallback(tick, emu.eventType.endFrame)
