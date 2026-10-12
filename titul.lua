-- titul.lua - VOLCAR LA PANTALLA DE TITULO (experimento controlado).
--
-- Por que existe: la reconstruccion de las pistas no casa (1-4 %) aunque
-- la VRAM y la CGRAM sean de verdad (medido en tipovram3: el tipo 1 y el
-- 21 son la misma memoria).  Para separar "el metodo de reconstruccion
-- esta mal" de "el volcado de la pista es de otro momento", aqui se vuelca
-- una pantalla que se ve entera, quieta y conocida: la de titulo.
--
-- Ademas escribe TODOS los registros del PPU, incluidos los de color math
-- que faltaban en spc_pistas.lua.
--
-- Salida (en LuaScriptData/titul/):
--   vram.bin 65536   cgram.bin 512   oam.bin 544   ppu.txt   titulo.png
--
-- ARRANQUE:
--   Mesen.exe --testrunner titul.lua "smash.sfc" --timeout=25

local carpeta = emu.getScriptDataFolder()
local TIPO_VRAM = 21     -- medido en tipovram2/tipovram3
local TIPO_CGRAM = 19    -- por tamano (512)
local TIPO_OAM = 18      -- por tamano (544)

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

local CLAVES = {
  "ppu.bgMode", "ppu.mainScreenLayers", "ppu.subScreenLayers",
  "ppu.directColorMode", "ppu.hiResMode", "ppu.overscanMode",
  "ppu.screenInterlace", "ppu.mode1Bg3Priority", "ppu.mosaicEnabled",
  "ppu.colorMathEnabled", "ppu.colorMathAddSubscreen",
  "ppu.colorMathSubtractMode", "ppu.colorMathHalveResult",
  "ppu.frameCount",
}

local function ppu_txt()
  local st = emu.getState()
  local l = { "# PPU de la pantalla de titulo" }
  for _, k in ipairs(CLAVES) do
    l[#l + 1] = string.format("  %-32s = %s", k, tostring(st[k]))
  end
  for n = 0, 3 do
    for _, campo in ipairs({ "tilemapAddress", "chrAddress", "hscroll",
                             "vscroll", "largeTiles", "doubleWidth",
                             "doubleHeight", "palette" }) do
      local k = string.format("ppu.layers[%d].%s", n, campo)
      l[#l + 1] = string.format("  %-32s = %s", k, tostring(st[k]))
    end
  end
  return table.concat(l, "\n") .. "\n"
end

local frames = 0
local fase = 1

local function por_frame()
  frames = frames + 1
  if frames == 900 and fase == 1 then
    fase = 2
    guardar("vram.bin", lee(0, 65536, TIPO_VRAM))
    guardar("cgram.bin", lee(0, 512, TIPO_CGRAM))
    guardar("oam.bin", lee(0, 544, TIPO_OAM))
    guardar("ppu.txt", ppu_txt())
    ap("volcado en frame 900")
    return true
  end
  if frames == 916 and fase == 2 then
    fase = 3
    local ok, png = pcall(function() return emu.takeScreenshot() end)
    if ok and type(png) == "string" then
      guardar("titulo.png", png)
      ap("captura en frame 916 (" .. #png .. " bytes)")
    else
      ap("captura FALLA")
    end
    ap("hecho")
    local h = io.open(carpeta .. "/log.txt", "w")
    if h then h:write(table.concat(lineas, "\n")); h:write("\n"); h:close() end
    return false
  end
  return true
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
