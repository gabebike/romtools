-- sonda_b553_int.lua - valores INTERNOS de $B553 en ejecucion real.
--
-- Por que: la reconstruccion estatica no cuadra con el T devuelto.  Se
-- registran los intermedios en los puntos exactos:
--   $B563 STA $20      A = T1 (tras $808CDF)
--   $B572 CLC          A = retorno de $808B65
--   $B576 STA $30      A = w (z + retorno)
--   $B584 LDA $34      memoria $34..$37 = n (producto w*(g2*8)+g2^2)
--   $B5A4 LDA $35      memoria $34..$37 antes de la raiz
--   $B5AC ASL          A = s (retorno de $808D73)
--   $B5B4 STA $30      A = v (((s<<4)-g2)>>1)
--   $B5BF LDA $34      A = q (retorno de $808CDF)
--   $B5C2 ADC $20      A = q antes de sumar T1
--   $B495 (llamador)   A = T final
--
-- Se detiene a los POCOS golpes: solo hacen falta muestras.

local carpeta = emu.getScriptDataFolder()
local frames = 0
local capturando = false
local terminado = false
local n_hits = 0
local TOPE_HITS = 8
local FRAME_FIN = 6000
local dentro = false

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

local function punto(tag, extra)
  if not dentro or terminado then return end
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0
  local s = string.format("%s f=%d A=%04X 20=%04X 30=%04X 32=%04X"
    .. " 34=%04X 35=%04X 36=%04X 37=%04X %s",
    tag, f,
    (tonumber(st["cpu.a"]) or 0) & 0xFFFF,
    u16(0x0020), u16(0x0030), u16(0x0032),
    u16(0x0034), u16(0x0035), u16(0x0036), u16(0x0037),
    extra or "")
  escribir("b553_int.log", s .. "\n", "a")
end

local function cb_entrada(addr, value, flags)
  if terminado then return end
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0
  if f < 2149 then return end
  dentro = true
  punto("ENT", string.format("Vz=%d z=%u g1=%u g2=%u",
    s16(0x1426), u16(0x1432), u8(0x0128), u8(0x012A)))
end

local function cb_ret(addr, value, flags)
  punto("RET")
  dentro = false
  n_hits = n_hits + 1
  if n_hits >= TOPE_HITS then
    terminado = true
    escribir("listo.txt", "hits=" .. n_hits .. "\n")
  end
end

local function mk(tag)
  return function(addr, value, flags) punto(tag) end
end

local ok, err = pcall(function()
  emu.addMemoryCallback(cb_entrada, emu.callbackType.exec, 0x81B553, 0x81B553,
    emu.cpuType.snes, emu.memType.snesMemory)
  emu.addMemoryCallback(cb_ret, emu.callbackType.exec, 0x81B495, 0x81B495,
    emu.cpuType.snes, emu.memType.snesMemory)
  for _, d in ipairs({
    { 0x81B563, "T1" }, { 0x81B572, "R8B65" }, { 0x81B576, "W" },
    { 0x81B584, "N" }, { 0x81B5A4, "PRE_SQRT" }, { 0x81B5AC, "S" },
    { 0x81B5B4, "V" }, { 0x81B5BF, "Q" }, { 0x81B5C2, "PRE_T" },
  }) do
    emu.addMemoryCallback(mk(d[2]), emu.callbackType.exec, d[1], d[1],
      emu.cpuType.snes, emu.memType.snesMemory)
  end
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

escribir("arrancado.txt", "sonda_b553_int.lua\n")
emu.addEventCallback(tick, emu.eventType.endFrame)
