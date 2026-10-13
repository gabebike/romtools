-- volcado17.lua - VOLCAR LOS CUATRO TIPOS DE 64 KB EN EL MISMO FRAME.
--
-- Sospecha nueva: el tipo 21 (y su alias el 1) NO es la VRAM del render:
-- su contenido es ruido de alta entropia sin estructura de tiles (4,4 % de
-- ceros, correlacion consecutiva 95 vs 102 barajado).  En cambio el tipo
-- 17, en prueba_mapeo.lua, muestra patrones repetitivos de 2 bytes
-- (00 1C 00 1C..., 00 73 00 73...) que parecen ENTRADAS DE MAPA.
--
-- Salida: v17/v20/v21/v1_<frame>.bin, cgram, ppu.txt y captura, todo del
-- mismo frame (900, pantalla de titulo ya cargada).
--
-- ARRANQUE:
--   Mesen.exe --testrunner volcado17.lua "smash.sfc" --timeout=25

local carpeta = emu.getScriptDataFolder()
local CLAVES = {
  "ppu.bgMode", "ppu.mainScreenLayers", "ppu.subScreenLayers",
  "ppu.directColorMode", "ppu.hiResMode", "ppu.overscanMode",
  "ppu.screenInterlace", "ppu.mode1Bg3Priority", "ppu.mosaicEnabled",
  "ppu.colorMathEnabled", "ppu.colorMathAddSubscreen",
  "ppu.colorMathSubtractMode", "ppu.colorMathHalveResult",
  "ppu.frameCount",
}

local function ap(s) print(s) end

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

local function ppu_txt()
  local st = emu.getState()
  local l = { "# PPU frame 900" }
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
local function por_frame()
  frames = frames + 1
  if frames == 900 then
    guardar("v17.bin", lee(0, 65536, 17))
    guardar("v20.bin", lee(0, 65536, 20))
    guardar("v21.bin", lee(0, 65536, 21))
    guardar("v1.bin", lee(0, 65536, 1))
    guardar("cgram.bin", lee(0, 512, 19))
    guardar("ppu.txt", ppu_txt())
    local ok, png = pcall(function() return emu.takeScreenshot() end)
    if ok and type(png) == "string" then guardar("cap.png", png) end
    ap("volcado completo en frame 900")
    return false
  end
  return true
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
