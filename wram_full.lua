-- wram_full.lua - WRAM COMPLETA (128 KB) EN FRAMES CONCRETOS.
--
-- Por que existe: la OAM de fin de frame no trae la pelota, y los canales DMA
-- a $2104 salen de buffers repartidos por la WRAM ($7E:2000, $6DA0, $6DE0,
-- $6E20, $6256).  El volcado de fisica solo cubria $0000-$1FFF.  Aqui se
-- vuelca la WRAM entera en frames con la pelota en pantalla, para localizar
-- la entrada de su sprite (y de paso el resto del estado).
--
-- SALIDA: wram_f<F>.bin (131072 bytes)
-- ARRANQUE: Mesen.exe --testrunner wram_full.lua "smash.sfc" --timeout=600

local carpeta = emu.getScriptDataFolder()
local frames = 0
local adaptado = false
local adaptas = 0
local ventana_adapta = nil
local n = 0
local objetivos = { [2746] = true, [2747] = true, [2748] = true, [2749] = true, [2750] = true }

local pulsaciones = {
  { 700, 720, "start", "titulo -> menu" },
  { 950, 970, "start", "Exhibition" },
  { 1150, 1165, "down", "GAME SELECT: bajar 1" },
  { 1180, 1195, "down", "GAME SELECT: bajar 2 -> Com vs Com" },
}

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
  if adaptado or frames < 1250 or frames > 7050 then return end
  if (frames - 1250) % 150 ~= 0 then return end
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" then return end
  if #png >= 20000 and adaptas < 12 then
    adaptas = adaptas + 1
    ventana_adapta = { frames + 1, frames + 21 }
  elseif #png >= 3000 then
    adaptado = true
    ventana_adapta = nil
    ap("adaptativo: pantalla de juego")
  end
end

local function por_frame()
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0
  adaptativo()
  if adaptado and objetivos[f] then
    guardar(string.format("wram_f%05d.bin", f), lee(0, 131072, 15))
    local ok, png = pcall(function() return emu.takeScreenshot() end)
    if ok and type(png) == "string" then
      guardar(string.format("f%05d.png", f), png)
    end
    n = n + 1
    ap(string.format("volcado WRAM completa frame %d (%d)", f, n))
    if n >= 5 then
      escribir("listo.txt", "wram_full completo\n")
      return false
    end
  end
  return false
end

emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)
emu.addEventCallback(por_frame, emu.eventType.endFrame)
