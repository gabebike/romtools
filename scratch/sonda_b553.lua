-- sonda_b553.lua - captura el estado REAL en $B553 y el T devuelto.
--
-- Por que: la traza WRAM no incluye $0128/$012A ni el valor de retorno de
-- $B553; sin eso la formula no se puede validar.  Aqui se engancha la
-- ejecucion en:
--   $81:B553  entrada  -> Vz, z, G1, G2, x, y, target, jugador
--   $81:B495  retorno  -> A = T
--   $81:B4AD  division positiva -> $37 = Vx, $32 = dx, $20 = T
--   $81:B4D6  division negativa -> $37 = |Vx|, $32 = |dx|, $20 = T
--
-- Navegacion: la misma de traza_outs2.lua (probada).

local carpeta = emu.getScriptDataFolder()
local frames = 0
local capturando = false
local terminado = false
local n_hits = 0
local TOPE_HITS = 400
local FRAME_FIN = 40000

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

-- navegacion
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

local function linea(tag, extra)
  if terminado then return end
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0
  if f < 2149 or f > FRAME_FIN then return end
  local y = (tonumber(st["cpu.y"]) or 0) & 0xFFFF
  local s = string.format("%s f=%d y=%04X A=%04X Vz=%d z=%u g1=%u g2=%u"
    .. " bx=%u by=%u tx0=%u tx1=%u p1x=%u p1y=%u p2x=%u p2y=%u %s",
    tag, f, y, (tonumber(st["cpu.a"]) or 0) & 0xFFFF,
    s16(0x1426), u16(0x1432), u8(0x0128), u8(0x012A),
    u8(0x142B) + 256 * u8(0x142C), u8(0x142F) + 256 * u8(0x1430),
    u16(0x10D0), u16(0x11D0),
    u8(0x102B), u8(0x102F), u8(0x112B), u8(0x112F),
    extra or "")
  escribir("b553.log", s .. "\n", "a")
end

local function cb_entrada(addr, value, flags)
  n_hits = n_hits + 1
  linea("ENT", "")
end

local function cb_ret(addr, value, flags)
  linea("RET", "")
end

local function cb_pos(addr, value, flags)
  linea("POS", string.format("T=%u dx=%u Vx=%d div37=%u",
    u16(0x0020), u16(0x0032), s16(0x0037), u16(0x0037)))
end

local function cb_neg(addr, value, flags)
  linea("NEG", string.format("T=%u dx=%u Vxabs=%u div37=%u",
    u16(0x0020), u16(0x0032), u16(0x0037), u16(0x0037)))
end

local ok, err = pcall(function()
  emu.addMemoryCallback(cb_entrada, emu.callbackType.exec, 0x81B553, 0x81B553,
    emu.cpuType.snes, emu.memType.snesMemory)
  emu.addMemoryCallback(cb_ret, emu.callbackType.exec, 0x81B495, 0x81B495,
    emu.cpuType.snes, emu.memType.snesMemory)
  emu.addMemoryCallback(cb_pos, emu.callbackType.exec, 0x81B4AD, 0x81B4AD,
    emu.cpuType.snes, emu.memType.snesMemory)
  emu.addMemoryCallback(cb_neg, emu.callbackType.exec, 0x81B4D6, 0x81B4D6,
    emu.cpuType.snes, emu.memType.snesMemory)
end)
if not ok then ap("ERROR callbacks: " .. tostring(err)) end

local function tick()
  if terminado then return false end
  frames = frames + 1
  en_encuesta()
  adaptativo()
  if capturando and n_hits >= TOPE_HITS then
    terminado = true
    escribir("listo.txt", "hits=" .. n_hits .. " frame=" .. frames .. "\n")
    ap("LISTO hits=" .. n_hits)
    return false
  end
  if frames >= FRAME_FIN then
    terminado = true
    escribir("listo.txt", "fin frame=" .. frames .. " hits=" .. n_hits .. "\n")
    ap("FIN frame=" .. frames .. " hits=" .. n_hits)
    return false
  end
  return false
end

escribir("arrancado.txt", "sonda_b553.lua\n")
emu.addEventCallback(tick, emu.eventType.endFrame)
