-- spc_prueba_poll.lua - ESCRIBIR EL MANDO EN EL MOMENTO EN QUE SE LEE
--
-- POR QUE EXISTE ESTE SCRIPT (cadena de mediciones, sin suposiciones)
-- ===================================================================
--   1) spc_pantalla.lua: "Start" con mayuscula no valia; con "start" si se
--      lee de vuelta en true.
--   2) spc_sin_mando.lua vs spc_prueba_start.lua: con 'start' mantenido del
--      700 al 1400 la pantalla hacia LO MISMO que sin mando (negro 1149-1349,
--      cancha 1499), o sea el juego no reaccionaba y la transicion la daba el
--      reloj del modo atraccion.
--   3) spc_prueba_puertos.lua: escrito en el frame 699, ya en el 700 se lee
--      false. El estado NO persiste de un frame al siguiente, y no es problema
--      de puerto (los puertos 1-4 ni siquiera tienen pad: getInput devuelve
--      la tabla vacia).
--
-- La causa esta en BaseControlManager::UpdateInputState():
--
--     device->ClearState();               <- nos pega el mando en vacio
--     device->SetStateFromInput();        <- teclado/raton reales (no hay)
--     ...providers...                     <- IInputProvider (ninguno)...
--     _emu->ProcessEvent(EventType::InputPolled, _cpuType);   <- AQUI
--     ...recorder...
--
-- Es decir: hay un evento (emu.eventType.inputPolled) que salta JUSTO
-- DESPUES de limpiar el estado y ANTES de que el juego haga su lectura de
-- joypad. Escribir ahi es el unico punto de todo el frame donde el boton
-- sobrevive hasta que la consola lo coge.
--
-- Este script no manda NADA en endFrame: solo dentro de inputPolled, y solo
-- entre los frames 700 y 1100, que es antes de la transicion por reloj del
-- 1149 (asi una reaccion del juego no se puede confundir con el atraccion).
-- Las capturas 750/850/950/1050 son la prueba: si sale un menu, funciona.
--
-- QUE DEJA
-- ========
--   poll/*.png        capturas
--   poll/diario.txt   que se escribio, en que frame y que se leyo despues
--
-- ARRANQUE (si Mesen2 GUI esta abierto, NO arranca en modo consola):
--   Mesen.exe --testrunner spc_prueba_poll.lua "smash.sfc" --timeout=150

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
local escrituras = 0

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

local INICIO, FIN = 700, 1100
local marcas_captura = { 750, 850, 950, 1050, 1150, 1450, 1700 }

-- Se registra ANTES de arrancar, para no perder ni el primer evento
local function en_encuesta()
  if frames >= INICIO and frames <= FIN then
    escrituras = escrituras + 1
    local ok, err = pcall(function()
      emu.setInput({ ["start"] = true }, 0)
    end)
    if not ok and escrituras == 1 then
      ap("setInput fallo dentro de inputPolled: " .. tostring(err))
    end
    -- comprobacion en caliente, en el MISMO instante en que se escribe:
    -- si aqui se lee true y el juego no reacciona, el problema seria otro
    if escrituras == 1 then
      local ok2, leido = pcall(function() return emu.getInput(0) end)
      local estado = "?"
      if ok2 and type(leido) == "table" then estado = tostring(leido["start"]) end
      ap("inputPolled frame " .. (tonumber(emu.getState()["frameCount"]) or 0) ..
          ": escrito 'start'=true, leido de vuelta=" .. estado)
    end
  end
end

emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)

local function por_frame()
  frames = frames + 1
  if frames == 1 then
    ap("registrado en emu.eventType.inputPolled (no se escribe nada en endFrame)")
  end
  for _, m in ipairs(marcas_captura) do
    if frames == m then captura("frame " .. m) end
  end
  if frames == 2000 then
    ap(string.format("RESUMEN: %d escrituras de 'start' entre los frames %d y %d",
      escrituras, INICIO, FIN))
  end
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
