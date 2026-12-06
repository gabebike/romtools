-- sonda_tabla_golpes.lua - captura la entrada de parametros de cada golpe.
--
-- $B35F recibe en A un puntero a $7E0000+X.  Alli estan los 4 bytes del
-- golpe: [0]=Spd (velocidad de profundidad), [1]=Vz (x16, con signo),
-- [2]=G1 (gravedad de subida), [3]=G2 (gravedad de bajada).
--
-- Se registran:
--   ENT  en $B35F: A(puntero), Y, los 4 bytes, $10B8,Y, $106E,Y,
--        posicion de jugador y pelota, targets $10D0+Y y $10D2+Y
--   PROF en $B439: $1422 ya calculado (profundidad) y $30/$32
--   VX   en $B50B: $141E ya calculado, $32 (Vx antes de escala), $10D2,Y
--
-- Se detiene tras TOPE golpes.

local carpeta = emu.getScriptDataFolder()
local frames = 0
local capturando = false
local terminado = false
local n_hits = 0
local TOPE_HITS = 120
local FRAME_FIN = 12000
local pendiente = nil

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

local function cb_ent(addr, value, flags)
  if terminado then return end
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0
  if f < 2149 then return end
  local a = (tonumber(st["cpu.a"]) or 0) & 0xFFFF
  local y = (tonumber(st["cpu.y"]) or 0) & 0xFFFF
  local p0 = emu.read((0x0000 + a) & 0x1FFFF, emu.memType.snesWorkRam)
  local p1 = emu.read((0x0001 + a) & 0x1FFFF, emu.memType.snesWorkRam)
  local p2 = emu.read((0x0002 + a) & 0x1FFFF, emu.memType.snesWorkRam)
  local p3 = emu.read((0x0003 + a) & 0x1FFFF, emu.memType.snesWorkRam)
  pendiente = { f = f, ptr = a }
  escribir("golpes.log", string.format(
    "ENT f=%d A=%04X Y=%03X spd=%u b1=%u g1=%u g2=%u id=%u char=%04X"
    .. " px=%u py=%u pz=%u bx=%u by=%u bz=%u tx=%u d2=%u\n",
    f, a, y, p0, p1, p2, p3,
    u16(0x10B8 + y), u16(0x106E + y),
    u8(0x102B + y), u8(0x102F + y), u8(0x1033 + y),
    u16(0x142B), u16(0x142F), u8(0x1433),
    u16(0x10D0 + y), u16(0x10D2 + y)), "a")
end

local function cb_prof(addr, value, flags)
  if terminado or not pendiente then return end
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0
  escribir("golpes.log", string.format(
    "PROF f=%d A=%04X 1422=%d 30=%04X 32=%04X\n",
    f, (tonumber(st["cpu.a"]) or 0) & 0xFFFF,
    s16(0x1422), u16(0x0030), u16(0x0032)), "a")
end

local function cb_vx(addr, value, flags)
  if terminado or not pendiente then return end
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0
  local y = (tonumber(st["cpu.y"]) or 0) & 0xFFFF
  escribir("golpes.log", string.format(
    "VX f=%d A=%04X 141E=%d 32=%04X d2=%u 20=%u\n",
    f, (tonumber(st["cpu.a"]) or 0) & 0xFFFF,
    s16(0x141E), u16(0x0032), u16(0x10D2 + y), u16(0x0020)), "a")
  pendiente = nil
  n_hits = n_hits + 1
  if n_hits >= TOPE_HITS then
    terminado = true
    escribir("listo.txt", "hits=" .. n_hits .. "\n")
    ap("LISTO hits=" .. n_hits)
  end
end

local ok, err = pcall(function()
  emu.addMemoryCallback(cb_ent, emu.callbackType.exec, 0x81B35F, 0x81B35F,
    emu.cpuType.snes, emu.memType.snesMemory)
  emu.addMemoryCallback(cb_prof, emu.callbackType.exec, 0x81B439, 0x81B439,
    emu.cpuType.snes, emu.memType.snesMemory)
  emu.addMemoryCallback(cb_vx, emu.callbackType.exec, 0x81B50B, 0x81B50B,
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

escribir("arrancado.txt", "sonda_tabla_golpes.lua\n")
emu.addEventCallback(tick, emu.eventType.endFrame)
