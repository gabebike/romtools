-- pruebas_capas.lua - QUE CAPA ES CADA DIRECCION? (escritura + captura)
--
-- Hallazgo: en la pantalla de titulo, rellenar el "tilemap de BG1" (0x4800)
-- con entradas fijas NO cambia la pantalla, pero corromper 256 bytes en esa
-- misma direccion si la cambia (el cielo se va a negro).  Eso cabe ser:
--   * esas bytes son datos de TILES de otra capa, o
--   * la direccion del mapa esta en otras unidades.
--
-- Este script lo decide escribiendo en TODAS las capas: para cada capa
-- (BG1..BG4) y cada escala (1 = bytes, 2 = palabras), rellena el tile 0x20
-- con un color solido y satura el supuesto mapa con esa entrada.  La capa
-- que se vea cambiada es la visible, y la escala que la cambie es la
-- unidad correcta.
--
-- ARRANQUE:
--   Mesen.exe --testrunner pruebas_capas.lua "smash.sfc" --timeout=35

local carpeta = emu.getScriptDataFolder()
local TIPO_VRAM = 21
local TILE = 0x20

-- direcciones segun getState() en la pantalla de titulo
local CAPAS = {
  { nom = "BG1", mapa = 0x4800, chr = 0x5000, n = 4096, bpp = 4 },
  { nom = "BG2", mapa = 0x6C00, chr = 0x0000, n = 2048, bpp = 4 },
  { nom = "BG3", mapa = 0x3000, chr = 0x7000, n = 4096, bpp = 2 },
  { nom = "BG4", mapa = 0x0000, chr = 0x0000, n = 2048, bpp = 4 },
}

local lineas = {}
local function ap(s)
  lineas[#lineas + 1] = s
  print(s)
  local h = io.open(carpeta .. "/log.txt", "w")
  if h then h:write(table.concat(lineas, "\n")); h:write("\n"); h:close() end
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
    local ok = pcall(emu.write, dir + i, cuerpo:byte(i + 1), tipo)
    if not ok then
      ap("  emu.write FALLA en " .. tostring(dir + i))
      return false
    end
  end
  return true
end

local function captura(nombre)
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if ok and type(png) == "string" then
    guardar(nombre, png)
  else
    ap("  captura FALLA: " .. nombre)
  end
end

local escala = 1
local capa = 1
local mapa_viejo = ""
local chr_viejo = ""

local frames = 0
local function por_frame()
  frames = frames + 1
  local b = 900 + ((escala - 1) * 4 + (capa - 1)) * 60
  local c = CAPAS[capa]
  local dirmapa = c.mapa * escala
  local dirchr = (c.chr + TILE * 32) * 1      -- los tiles siempre en bytes*escala

  if frames == b then
    ap(string.format("--- %s escala x%d (mapa 0x%04X chr 0x%04X) ---",
      c.nom, escala, dirmapa, dirchr))
    captura(string.format("%s_e%d_antes.png", c.nom, escala))
    mapa_viejo = lee(dirmapa, c.n, TIPO_VRAM)
    chr_viejo = lee(dirchr, c.bpp == 4 and 32 or 16, TIPO_VRAM)
    return true
  end

  if frames == b + 5 then
    -- tile solido de indice de color 1
    local tam = c.bpp == 4 and 32 or 16
    local mitad = tam / 2
    escribe(dirchr, string.rep(string.char(255), mitad)
      .. string.rep(string.char(0), mitad), TIPO_VRAM)
    -- saturar el mapa con la entrada tile 0x20 paleta 0
    local partes = {}
    for i = 1, math.floor(c.n / 256) do
      partes[#partes + 1] = string.rep(
        string.char(TILE % 256, math.floor(TILE / 256)), 128)
    end
    escribe(dirmapa, table.concat(partes), TIPO_VRAM)
    return true
  end

  if frames == b + 10 then
    captura(string.format("%s_e%d_despues.png", c.nom, escala))
    return true
  end

  if frames == b + 15 then
    escribe(dirmapa, mapa_viejo, TIPO_VRAM)
    escribe(dirchr, chr_viejo, TIPO_VRAM)
    capa = capa + 1
    if capa > 4 then
      capa = 1
      escala = escala + 1
      if escala > 2 then
        ap("hecho")
        return false
      end
    end
    return true
  end

  return true
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
