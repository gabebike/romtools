-- spc_prueba_puertos.lua - POR QUE EL JUEGO NO NOS ESCUCHA?
--
-- POR QUE ESTE SCRIPT
-- ===================
-- Ya estan descartadas dos explicaciones por medicion, no por suposicion:
--
--   * spc_pantalla.lua: el nombre SI importaba ("Start" no valia, "start" si,
--     y este se lee de vuelta en true).
--   * spc_sin_mando.lua vs spc_prueba_start.lua: con 'start' mantenido del 700
--     al 1400 la pantalla hace EXACTMENTO lo mismo que sin mando ninguno
--     (titulo al 1049, negro del 1149 al 1349, cancha al 1499, marcador al
--     1699). Es decir: el juego no reacciona, y la transicion la manda el
--     reloj del modo atraccion.
--
-- Quedan dos cosas por medir:
--
--   1. SI EL ESTADO PERSISTE. emu.setInput se llama dentro de un endFrame:
--      si el control manager limpia el estado al empezar el frame siguiente,
--      el boton solo esta pulsado "para nada" y hay que volver a escribirlo
--      cada frame. Se manda UNA vez en el 700 y se lee en 701, 705 y 710 SIN
--      volver a escribir.
--
--   2. SI ES OTRO PUERTO. Se manda a los puertos 0 a 4 a la vez (el juego
--      solo puede leer el suyo) y se comprueba antes del frame 1149, que es
--      cuando salta la transicion por reloj y no nos deja ver la reaccion.
--
-- QUE DEJA
-- ========
--   puertos/*.png        capturas
--   puertos/diario.txt   persistencia por frame + estado por puerto
--
-- ARRANQUE (si Mesen2 GUI esta abierto, NO arranca en modo consola):
--   Mesen.exe --testrunner spc_prueba_puertos.lua "smash.sfc" --timeout=150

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

local function captura(motivo)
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
    ap(string.format("CAPTURA %02d frame=%d %d bytes (%s)", capturas, f, #png, motivo))
  end
end

local function estado_puerto(p)
  local ok, leido = pcall(function() return emu.getInput(p) end)
  if ok and type(leido) == "table" then
    local partes = {}
    for _, b in ipairs({ "start", "a", "b", "up", "down", "left", "right" }) do
      if leido[b] ~= nil then
        partes[#partes + 1] = b .. "=" .. tostring(leido[b])
      end
    end
    return table.concat(partes, " ")
  end
  return "getInput(" .. p .. ") fallo: " .. tostring(leido)
end

local function pulsa_puerto(p)
  local ok, err = pcall(function() emu.setInput({ ["start"] = true }, p) end)
  if not ok then ap("setInput puerto " .. p .. " fallo: " .. tostring(err)) end
end

local marcas_captura = { 800, 900, 1000, 1100, 1250, 1450 }

local function por_frame()
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0

  -- 1) una sola escritura en el 700, y despues SOLO lectura
  if frames == 700 then
    for p = 0, 4 do pulsa_puerto(p) end
    ap("escrito 'start' en puertos 0-4 en frame " .. f)
  elseif frames == 701 or frames == 705 or frames == 710 then
    for p = 0, 4 do
      ap("  frame " .. f .. " puerto " .. p .. ": " .. estado_puerto(p))
    end
  end

  -- 2) a partir del 750, reescribir cada frame por si el estado no persiste
  if frames >= 750 and frames <= 1100 then
    for p = 0, 4 do pulsa_puerto(p) end
  end

  for _, m in ipairs(marcas_captura) do
    if frames == m then captura("frame " .. m) end
  end
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
