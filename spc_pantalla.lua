-- spc_pantalla.lua - QUE PANTALLA SE VE MIENTRAS SE MANDA Start?
--
-- POR QUE ESTE SCRIPT
-- ===================
-- spc_partido.lua mando Start cuatro veces (frames 119, 419, 699, 999) y
-- volco la APU en los frames donde ENVX acusaba sonido: salieron 36 wavs
-- convertibles, pero todos con rafagas de 5-8 segundos de 33, o sea EFECTOS
-- y no musica sostenida. Antes de dar mas mandos a ciegas hay que VER donde
-- esta el juego: si el cuarto Start ya entro en partido, si se quedo en el
-- menu, o si el titulo pide otra cosa.
--
-- COMO SE CAPTURA (nada supuesto)
-- ================================
-- LuaApi::TakeScreenshot hace:
--     stringstream ss;
--     _emu->GetVideoDecoder()->TakeScreenshot(ss);
--     l.Return(ss.str());
-- O sea: emu.takeScreenshot() sin argumentos y devuelve UNA CADENA con los
-- bytes de la imagen. Si se abre el fichero en "wb" y se escribe tal cual,
-- sale el PNG. (Si se abriera en "w", Windows convertiria \n y el PNG
-- saldria roto: por eso "wb".)
--
-- QUE DEJA
-- ========
--   pantalla/NNN_fXXXXX.png  10 capturas repartidas por el arranque
--   pantalla/diario.txt      que Start se mando y cuando se capturo
--
-- ARRANQUE (si Mesen2 GUI esta abierto, NO arranca en modo consola):
--   Mesen.exe --testrunner spc_pantalla.lua "smash.sfc" --timeout=120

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
local soltado = true
local frames = 0

local function captura(motivo)
  local f = tonumber(emu.getState()["frameCount"]) or 0
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" or #png < 100 then
    ap("CAPTURA FALLIDA frame " .. f .. " (" .. motivo .. "): " .. tostring(png))
    return
  end
  capturas = capturas + 1
  local nombre = string.format("%s/%03d_f%05d.png", carpeta, capturas, f)
  local h = io.open(nombre, "wb")
  if h then
    h:write(png)
    h:close()
    ap(string.format("CAPTURA %02d  frame=%d  %d bytes  motivo=%s  (%s)",
      capturas, f, #png, motivo, nombre))
  else
    ap("no se pudo abrir " .. nombre)
  end
end

local function pulsa(boton)
  local t = {}
  t[boton] = true
  local ok, err = pcall(function() emu.setInput(t, 0) end)
  if not ok then
    ap("setInput fallo: " .. tostring(err))
    return false
  end
  -- comprobacion: leer de vuelta lo que se ha quedado pulsado. La version
  -- anterior mando "Start" con S mayuscula y el juego NO reaccionaba: en la
  -- captura del frame 789 seguia poniendo "PRESS START BUTTON". El motivo es
  -- que emu.getInput(0) devuelve los nombres en minuscula ("start", "up",
  -- "a"...), y un nombre que no existe en la tabla se ignora sin error.
  local ok2, leido = pcall(function() return emu.getInput(0) end)
  local estado = "?"
  if ok2 and type(leido) == "table" then estado = tostring(leido[boton]) end
  ap("  -> '" .. boton .. "' leido de vuelta: " .. estado)
  return ok2 and type(leido) == "table" and leido[boton] == true
end

local function suelta()
  pcall(function() emu.setInput({}, 0) end)
end

-- El titulo sale hacia el frame 500 (captura 003 del intento anterior), asi
-- que los Start empiezan en 600, cada 200 frames, con captura 100 despues
-- para ver que ha hecho el juego con cada uno.
local marcas_start = { 600, 800, 1000, 1200, 1400, 1600 }
local marcas_captura = { 700, 900, 1100, 1300, 1500, 1700, 2100, 2700, 3500, 4600 }

local function por_frame()
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0

  for _, m in ipairs(marcas_start) do
    if frames == m then
      pulsa("start")
      soltado = false
      ap("PULSA Start (frame " .. f .. ")")
    end
  end
  if not soltado then
    local suelto = false
    for _, m in ipairs(marcas_start) do
      if frames == m + 10 then suelto = true end
    end
    if suelto then
      suelta()
      soltado = true
      ap("SUELTA Start (frame " .. f .. ")")
    end
  end

  for _, m in ipairs(marcas_captura) do
    if frames == m then
      captura("frame " .. m)
    end
  end
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
