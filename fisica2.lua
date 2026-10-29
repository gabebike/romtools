-- fisica2.lua - 400 FRAMES DE PARTIDO: WRAM COMPLETA + OAM + PNG.
--
-- Por que existe: la OAM de fin de frame NO trae la pelota (se escribe a mitad
-- de frame por DMA/HDMA a $2104) y el estado no estaba en $0000-$1FFF.  Aqui
-- se vuelca la WRAM entera y un PNG por frame, para identificar el estado de
-- la pelota correlacionando su posicion en pantalla (pixel amarillo) con
-- cada palabra de la RAM.
--
-- SALIDA: wram.bin (<u32 frame><131072>) | oam.bin (<u32><544>)
--         f<NNNNN>.png (uno por frame) | listo.txt
-- ARRANQUE: Mesen.exe --testrunner fisica2.lua "smash.sfc" --timeout=900

local carpeta = emu.getScriptDataFolder()
local frames = 0
local capturando = false
local terminado = false
local capturados = 0
local n_png = 0
local JUEGO_MAX = 400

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

local function escribir(nombre, texto, modo)
  local h = io.open(carpeta .. "/" .. nombre, modo or "w")
  if h then h:write(texto); h:close(); return true end
  return false
end

local function ap(s)
  escribir("diario.txt", s .. "\n", "a")
  print(s)
end

local function guardar(nombre, cuerpo)
  local h = io.open(carpeta .. "/" .. nombre, "wb")
  if h then h:write(cuerpo); h:close(); return true end
  return false
end

local function log_bin(nombre, cuerpo)
  local h = io.open(carpeta .. "/" .. nombre, "ab")
  if h then h:write(cuerpo); h:close(); return true end
  return false
end

local function lee(dir, nbytes, t)
  local partes = {}
  local actual = dir
  local pendiente = nbytes
  while pendiente > 0 do
    local trozo = math.min(pendiente, 256)
    local args = {}
    for i = 1, trozo do args[i] = emu.read(actual + i - 1, t) end
    partes[#partes + 1] = string.char(table.unpack(args))
    actual = actual + trozo
    pendiente = pendiente - trozo
  end
  return table.concat(partes)
end

local function u32(f)
  return string.char(f % 256, math.floor(f / 256) % 256,
    math.floor(f / 65536) % 256, math.floor(f / 16777216) % 256)
end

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
  if #png >= 20000 and adaptas < ADAPTA_TOPE then
    adaptas = adaptas + 1
    ventana_adapta = { frames + 1, frames + 21 }
    ap(string.format("adaptativo frame=%d tam=%d (menu) -> aprieta", f, #png))
  elseif #png >= 3000 then
    adaptado = true
    ventana_adapta = nil
    ap(string.format("adaptativo frame=%d tam=%d (juego) -> CAPTURA", f, #png))
  end
end

local function por_frame()
  if terminado then return false end
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0

  adaptativo()
  if not capturando and adaptado and f >= 2600 then
    capturando = true
    ap("CAPTURA desde frame=" .. f)
  end

  if capturando then
    log_bin("wram.bin", u32(f) .. lee(0, 131072, 15))
    log_bin("oam.bin", u32(f) .. lee(0, 544, 18))
    local ok, png = pcall(function() return emu.takeScreenshot() end)
    if ok and type(png) == "string" then
      if guardar(string.format("f%05d.png", f), png) then n_png = n_png + 1 end
    end
    capturados = capturados + 1
    if capturados % 50 == 0 then
      ap(string.format("F%05d capturados=%d png=%d", f, capturados, n_png))
    end
    if capturados >= JUEGO_MAX then
      terminado = true
      escribir("listo.txt", string.format("fisica2: %d frames, png=%d\n", capturados, n_png))
      ap(string.format("LISTO %d frames png=%d", capturados, n_png))
      return false
    end
  end
  return false
end

emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)
emu.addEventCallback(por_frame, emu.eventType.endFrame)
