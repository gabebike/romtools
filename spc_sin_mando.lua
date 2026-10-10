-- spc_sin_mando.lua - LA TRANSICION DEL TITULO ES POR TIEMPO O POR MANDO?
--
-- POR QUE ESTE SCRIPT
-- ===================
-- spc_prueba_start.lua dejo una duda: con 'start' mantenido pulsado del frame
-- 700 al 1400, el titulo se ve hasta el 1049, hay negro del 1149 al 1349, y
-- luego cancha (1499) y marcador (1699). PERO la corrida donde los mandos no
-- funcionaban llegaba a la cancha en el MISMO frame 1499. Si las dos llegan
-- igual, lo normal es que el negro sea el modo atraccion pasando de pantalla
-- por su cuenta, y que el Start no este sirviendo de nada.
--
-- Para separarlo no hace falta reinterpretar nada: basta una corrida SIN NINGUN
-- mando, con capturas cada 50 frames justo en la ventana dudosa (1050-1750).
--   * Si el negro y la cancha salen en los mismos frames que con mando,
--     el juego no nos esta escuchando.
--   * Si sin mando el titulo se queda mas tiempo, si que lo escucha.
--
-- QUE DEJA
-- ========
--   sin_mando/*.png        capturas en la ventana 1050-1750
--   sin_mando/diario.txt   frame y tamano de cada captura
--
-- ARRANQUE (si Mesen2 GUI esta abierto, NO arranca en modo consola):
--   Mesen.exe --testrunner spc_sin_mando.lua "smash.sfc" --timeout=120

local carpeta = emu.getScriptDataFolder()
local diario = carpeta .. "/diario.txt"

local function ap(s)
  local h = io.open(diario, "a")
  if h then
    h:write(s)
    h:write("\n")
    h:close()
  end
  print(s)
end

local capturas = 0
local frames = 0

local function captura()
  local f = tonumber(emu.getState()["frameCount"]) or 0
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" or #png < 100 then
    ap("CAPTURA FALLIDA frame " .. f .. ": " .. tostring(png))
    return
  end
  capturas = capturas + 1
  local nombre = string.format("%s/%03d_f%05d.png", carpeta, capturas, f)
  local h = io.open(nombre, "wb")
  if h then
    h:write(png)
    h:close()
    ap(string.format("CAPTURA %02d frame=%d %d bytes", capturas, f, #png))
  end
end

-- Cada 50 frames entre 1050 y 1750, que es justo donde se ve o no el negro
local marcas = {}
for m = 1050, 1750, 50 do
  marcas[#marcas + 1] = m
end
marcas[#marcas + 1] = 2000
marcas[#marcas + 1] = 2600

local function por_frame()
  frames = frames + 1
  -- SIN setInput: no se manda absolutamente nada en toda la corrida
  for _, m in ipairs(marcas) do
    if frames == m then captura() end
  end
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
