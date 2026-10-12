-- pruebas_mapa.lua - CONFIRMAR LAS UNIDADES DE MAPA Y CHR CON ESCRITURAS
--
-- Por que existe: la VRAM volcada y la CGRAM son de verdad (tipovram2/3),
-- pero renderizando con los registros de getState() sale ruido ni siquiera
-- en la pantalla de titulo (scroll 0).  Algo en las unidades esta mal.
--
-- Este script no interpreta nada: ESCRIBE en la VRAM y mira la pantalla.
-- Para cada escala (1 y 2, por si tilemapAddress estuviera en palabras):
--   1. captura la pantalla
--   2. escribe un tile SOLIDO de indice de color 1 en el tile 0x20 de chr
--   3. rellena TODA la region del tilemap con entradas = tile 0x20, paleta 0
--   4. captura de nuevo
--   5. restaura lo escrito
-- Si la escala es la correcta, la pantalla entera se llena del color
-- CGRAM[1].  Comparar en Python.
--
-- ARRANQUE:
--   Mesen.exe --testrunner pruebas_mapa.lua "smash.sfc" --timeout=30

local carpeta = emu.getScriptDataFolder()
local TIPO_VRAM = 21
local MAPA = 0x4800        -- BG1 segun getState en la pantalla de titulo
local CHR = 0x5000
local NM = 4096            -- 64 x 32 entradas de 2 bytes
local TILE = 0x20

local lineas = {}
local function ap(s)
  lineas[#lineas + 1] = s
  print(s)
end

local function guardar(nombre, cuerpo)
  local h = io.open(carpeta .. "/" .. nombre, "wb")
  if h then h:write(cuerpo); h:close() return true end
  return false
end

local function lee(dir, n, tipo)
  local partes = {}
  local actual = dir
  local pendiente = n
  while pendiente > 0 do
    local trozo = math.min(pendiente, 256)
    local args = {}
    for i = 1, trozo do
      args[i] = emu.read(actual + i - 1, tipo)
    end
    partes[#partes + 1] = string.char(table.unpack(args))
    actual = actual + trozo
    pendiente = pendiente - trozo
  end
  return table.concat(partes)
end

local function escribe(dir, cuerpo, tipo)
  for i = 0, #cuerpo - 1 do
    local ok, err = pcall(emu.write, dir + i, cuerpo:byte(i + 1), tipo)
    if not ok then
      ap("  emu.write FALLA: " .. tostring(err))
      return false
    end
  end
  return true
end

local function captura(nombre)
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if ok and type(png) == "string" then
    guardar(nombre, png)
    ap("captura " .. nombre .. " (" .. #png .. " bytes)")
  else
    ap("captura " .. nombre .. " FALLA")
  end
end

local function rellena(pares, n)
  -- n pares (2 bytes) de 0x20,0x00
  local partes = {}
  for i = 1, n, 128 do
    local trozo = {}
    for _ = 1, 128 do
      trozo[#trozo + 1] = 0x20
      trozo[#trozo + 1] = 0x00
    end
    partes[#partes + 1] = string.char(table.unpack(trozo))
  end
  return table.concat(partes)
end

local escala = 1
local mapa_viejo = ""
local tile_viejo = ""
local frames = 0

local function por_frame()
  frames = frames + 1
  local b = 900 + (escala - 1) * 80

  if frames == b then
    ap(string.format("--- escala x%d ---", escala))
    captura(string.format("s%d_antes.png", escala))
    mapa_viejo = lee(MAPA * escala, NM, TIPO_VRAM)
    tile_viejo = lee(CHR * escala + TILE * 32, 32, TIPO_VRAM)
    return true
  end

  if frames == b + 5 then
    -- tile solido de indice de color 1
    local tile = string.rep(string.char(255), 16)
      .. string.rep(string.char(0), 16)
    escribe(CHR * escala + TILE * 32, tile, TIPO_VRAM)
    escribe(MAPA * escala, rellena(0x20, NM // 2), TIPO_VRAM)
    ap(string.format("  tile 0x%04X solido y mapa 0x%04X relleno (escala x%d)",
      CHR * escala + TILE * 32, MAPA * escala, escala))
    return true
  end

  if frames == b + 10 then
    captura(string.format("s%d_despues.png", escala))
    return true
  end

  if frames == b + 15 then
    escribe(MAPA * escala, mapa_viejo, TIPO_VRAM)
    escribe(CHR * escala + TILE * 32, tile_viejo, TIPO_VRAM)
    ap(string.format("  restaurado (escala x%d)", escala))
    escala = escala + 1
    if escala > 2 then
      ap("hecho")
      local h = io.open(carpeta .. "/log.txt", "w")
      if h then h:write(table.concat(lineas, "\n")); h:write("\n"); h:close() end
      return false
    end
    return true
  end

  return true
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
