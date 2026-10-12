-- tipovram2.lua - CUAL DE LOS TIPOS DE 64 KB ES LA VRAM? (por pantalla)
--
-- Que hace: sobre la pantalla de titulo (quieta), para cada tipo candidato
-- de 64 KB (1, 17, 20, 21) mas un ENSAYO EN BLANCO:
--   1. captura la pantalla tal cual (base)
--   2. lee 256 bytes en la direccion del tilemap de BG1
--   3. los sustituye por 0xFF (destroza el mapa)
--   4. captura de nuevo
--   5. restaura los bytes originales
-- Si el tipo ES la VRAM, su captura sale destrozada y la del ensayo en
-- blanco sale igual que su base.  Compara en Python: aqui solo se guardan
-- los PNG.
--
-- La direccion del tilemap se lee del propio PPU en el frame 10, para no
-- suponer nada.
--
-- ARRANQUE:
--   Mesen.exe --testrunner tipovram2.lua "smash.sfc" --timeout=30

local carpeta = emu.getScriptDataFolder()
local EN_BLANCO = -1                      -- ensayo sin escribir nada
local TIPOS = { EN_BLANCO, 1, 17, 20, 21 }
local N = 256

local lineas = {}
local function ap(s)
  lineas[#lineas + 1] = s
  print(s)
  local h = io.open(carpeta .. "/tipovram2.txt", "w")
  if h then h:write(table.concat(lineas, "\n")); h:write("\n"); h:close() end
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
  local actual = dir
  for i = 1, #cuerpo do
    local ok, err = pcall(emu.write, actual, cuerpo:byte(i), tipo)
    if not ok then
      ap("  emu.write tipo " .. tostring(tipo) .. " FALLA: " .. tostring(err))
      return false
    end
    actual = actual + 1
  end
  return true
end

local function captura(nombre)
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" then
    ap("  captura " .. nombre .. " FALLA")
    return
  end
  local h = io.open(carpeta .. "/" .. nombre, "wb")
  if h then h:write(png); h:close() end
end

local frames = 0
local dir_mapa = -1
local idx_tipo = 1
local pend = ""
local fase = "lee"

-- cada tipo ocupa 60 frames: base en B, destrozo en B+1, captura en B+16
-- (mismo punto del parpadeo que B), restauracion en B+17
local B0 = 900
local PASO = 60

local function por_frame()
  frames = frames + 1

  if frames == B0 - 1 then
    local st = emu.getState()
    dir_mapa = tonumber(st["ppu.layers[0].tilemapAddress"]) or -1
    ap(string.format("tilemap BG1 = %d (0x%04X)", dir_mapa, dir_mapa))
    ap(string.format("bgMode=%s main=%s sub=%s", tostring(st["ppu.bgMode"]),
      tostring(st["ppu.mainScreenLayers"]), tostring(st["ppu.subScreenLayers"])))
    for l = 0, 3 do
      ap(string.format("  BG%d map=%s chr=%s", l + 1,
        tostring(st["ppu.layers[" .. l .. "].tilemapAddress"]),
        tostring(st["ppu.layers[" .. l .. "].chrAddress"])))
    end
    return true
  end

  local b = B0 + (idx_tipo - 1) * PASO
  local t = TIPOS[idx_tipo]

  if t == nil then
    if frames == b then
      ap("hecho")
      return false
    end
    return true
  end

  if frames == b then
    captura(string.format("base%d.png", idx_tipo))
    if t == EN_BLANCO then
      ap(string.format("[%d] ensayo en BLANCO (sin escribir)", idx_tipo))
    else
      pend = lee(dir_mapa, N, t)
      ap(string.format("[%d] tipo %d: %d bytes leidos en 0x%04X", idx_tipo,
        t, #pend, dir_mapa))
    end
    return true
  end

  if frames == b + 1 and t ~= EN_BLANCO then
    if escribe(dir_mapa, string.rep(string.char(255), N), t) then
      ap(string.format("  destrozados %d bytes en tipo %d", N, t))
    end
    return true
  end

  if frames == b + 16 then
    captura(string.format("rot%d.png", idx_tipo))
    return true
  end

  if frames == b + 17 and t ~= EN_BLANCO then
    escribe(dir_mapa, pend, t)
    ap(string.format("  tipo %d restaurado", t))
    idx_tipo = idx_tipo + 1
    return true
  end

  if frames == b + 18 and t == EN_BLANCO then
    idx_tipo = idx_tipo + 1
    return true
  end

  return true
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
