-- anim.lua - Volcado en cascada de VRAM(tipo 17) + CGRAM + captura en
-- varios frames para detectar animacion en la pantalla de titulo
-- (ciclo de paleta, tiles por frame u OBJ).
--
-- Salida: v17_<frame>.bin, cgram_<frame>.bin, cap_<frame>.png en la
-- carpeta de datos del script.
--
-- ARRANQUE:
--   Mesen.exe --testrunner anim.lua "smash.sfc" --timeout=25

local carpeta = emu.getScriptDataFolder()
local OBJETIVOS = { [900] = true, [901] = true, [902] = true, [903] = true,
                    [910] = true, [920] = true }
local hechos = {}
local frames = 0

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

local function por_frame()
  frames = frames + 1
  if OBJETIVOS[frames] and not hechos[frames] then
    hechos[frames] = true
    local n = string.format("%04d", frames)
    guardar("v17_" .. n .. ".bin", lee(0, 65536, 17))
    guardar("cgram_" .. n .. ".bin", lee(0, 512, 19))
    local ok, png = pcall(function() return emu.takeScreenshot() end)
    if ok and type(png) == "string" then guardar("cap_" .. n .. ".png", png) end
    print("volcado frame " .. n)
  end
  if frames >= 920 then
    print("listo")
    return false
  end
  return true
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
