-- spc_prueba_start.lua - EL JUEGO ACEPTA EL MANDO, O NO?
--
-- POR QUE ESTE SCRIPT
-- ===================
-- Dos corridas de spc_pantalla.lua han dado pantallas IGUALES con las
-- pulsaciones sin registrar ("Start" con mayuscula) y con ellas registradas
-- ("start" leido de vuelta = true): en ambas, en el frame ~1099 sigue saliendo
-- el titulo y en el ~1499 la cancha. Es decir: o el juego no ve el mando, o lo
-- ve en una ventana que nos saltamos.
--
-- La prueba que separa las dos cosas es MANTENER el boton pulsado durante
-- varios frames seguidos y capturar muy de cerca: si el juego mira el mando
-- una sola vez por frame, en 700 frames de pulsacion sostenida tiene que
-- reaccionar (titulo -> menu) SI O SI. Si no reacciona, el problema no es el
-- timing: es que el boton no llega (puerto, dispositivo o nombre).
--
-- Ademas se comprueba en caliente, frame a frame, que el estado sigue ahi:
-- si setInput vale true al pulsar pero al frame siguiente ya es nil/false,
-- entonces el control manager lo esta sobrescribiendo cada frame.
--
-- QUE DEJA
-- ========
--   prueba_start/*.png        capturas cada 100 frames
--   prueba_start/diario.txt   estado de 'start' frame a frame + capturas
--
-- ARRANQUE (si Mesen2 GUI esta abierto, NO arranca en modo consola):
--   Mesen.exe --testrunner spc_prueba_start.lua "smash.sfc" --timeout=150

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

-- Pulsacion sostenida: se escribe cada frame desde INICIO hasta FIN
local INICIO, FIN = 700, 1400
local marcas_captura = { 650, 750, 850, 950, 1050, 1150, 1250, 1350, 1500, 1700 }

local estado_anterior = nil
local frames = 0

local function por_frame()
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0

  if f >= INICIO and f <= FIN then
    local ok = pcall(function()
      emu.setInput({ ["start"] = true }, 0)
    end)
    if not ok and f == INICIO then ap("setInput fallo") end
  elseif f == FIN + 1 then
    pcall(function() emu.setInput({}, 0) end)
    ap("SUELTA start (frame " .. f .. ")")
  end

  -- comprobar frame a frame que el estado persiste (solo cuando cambia,
  -- para no rellenar el diario de 700 lineas iguales)
  local ok2, leido = pcall(function() return emu.getInput(0) end)
  local estado = "?"
  if ok2 and type(leido) == "table" then
    estado = tostring(leido["start"])
  end
  if estado ~= estado_anterior then
    ap("frame " .. f .. ": start = " .. estado)
    estado_anterior = estado
  end

  for _, m in ipairs(marcas_captura) do
    if frames == m then captura("frame " .. m) end
  end
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
