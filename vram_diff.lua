-- vram_diff.lua - QUE CAMBIA EN LA VRAM ENTRE FRAMES DE PARTIDO.
--
-- Por que existe: la pelota del partido NO esta en la OAM (medido en los 1200
-- frames de fisica: en el 2749 se ve en pantalla en (80,135) y no hay sprite
-- ahi).  Si la pelota es un tile de una capa de fondo, la VRAM o el tilemap
-- tienen que cambiar frame a frame justo en su posicion.  Este script vuelca
-- VRAM+CGRAM+OAM+PNG y el estado de capas en frames consecutivos de partido.
--
-- SALIDA: vram_f<F>.bin cgram_f<F>.bin oam_f<F>.bin f<F>.png capas_f<F>.txt
-- ARRANQUE: Mesen.exe --testrunner vram_diff.lua "smash.sfc" --timeout=600

local carpeta = emu.getScriptDataFolder()
local frames = 0
local adaptado = false
local adaptas = 0
local ventana_adapta = nil
local n = 0
local DESDE, HASTA = 2746, 2754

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

local function capas(f)
  local st = emu.getState()
  local h = {}
  h[#h + 1] = string.format("frame %d bgMode=%s mainLayers=%s subLayers=%s oamBase=%s extbg=%s",
    f, tostring(st["ppu.bgMode"]), tostring(st["ppu.mainScreenLayers"]),
    tostring(st["ppu.subScreenLayers"]), tostring(st["ppu.oamBaseAddress"]),
    tostring(st["ppu.extBgEnabled"]))
  for i = 0, 3 do
    h[#h + 1] = string.format(
      "  bg%d tilemap=%s chr=%s big=%s alto2=%s ancho2=%s h=%s v=%s",
      i + 1, tostring(st["ppu.layers[" .. i .. "].tilemapAddress"]),
      tostring(st["ppu.layers[" .. i .. "].chrAddress"]),
      tostring(st["ppu.layers[" .. i .. "].largeTiles"]),
      tostring(st["ppu.layers[" .. i .. "].doubleHeight"]),
      tostring(st["ppu.layers[" .. i .. "].doubleWidth"]),
      tostring(st["ppu.layers[" .. i .. "].hscroll"]),
      tostring(st["ppu.layers[" .. i .. "].vscroll"]))
  end
  escribir(string.format("capas_f%05d.txt", f), table.concat(h, "\n") .. "\n")
end

local function por_frame()
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0
  adaptativo()
  if adaptado and f >= DESDE and f <= HASTA then
    guardar(string.format("vram_f%05d.bin", f), lee(0, 65536, 17))
    guardar(string.format("cgram_f%05d.bin", f), lee(0, 512, 19))
    guardar(string.format("oam_f%05d.bin", f), lee(0, 544, 18))
    local ok, png = pcall(function() return emu.takeScreenshot() end)
    if ok and type(png) == "string" then guardar(string.format("f%05d.png", f), png) end
    capas(f)
    n = n + 1
    ap(string.format("volcado frame %d (%d/%d)", f, n, HASTA - DESDE + 1))
    if n >= HASTA - DESDE + 1 then
      escribir("listo.txt", "vram_diff completo\n")
      return false
    end
  end
  return false
end

emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)
emu.addEventCallback(por_frame, emu.eventType.endFrame)
