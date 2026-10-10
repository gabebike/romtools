-- spc_navega.lua - LLEGAR A UN PARTIDO CON EL MANDO FUNCIONANDO
--
-- POR QUE EXISTE ESTE SCRIPT
-- =========================
-- HALLAZGOS 11.4: el mando solo llega al juego si se escribe dentro del
-- callback de emu.eventType.inputPolled, porque BaseControlManager::
-- UpdateInputState() limpia el estado y DESPUES dispara ese evento.  Escrito
-- en endFrame, la pantalla hacia lo mismo que sin mando (la demostracion
-- automatica avanzaba por reloj).
--
-- spc_prueba_poll.lua lo dejo demostrado: con un solo 'start' en el 700, en
-- el 849 ya salia el menu  Exhibition / Tournament / Option  con el cursor en
-- Exhibition.  Este script aprieta 'start' otras cuatro veces y captura 12
-- veces para VER que hay detras de cada tecla, porque hasta ahora nadie sabe
-- cuantas pantallas hay (¿tipo de partido? ¿personajes? ¿pista?) ni en que
-- frame cae el partido.  No se supone: se mira.
--
-- Ademas, en cada captura se anota ENVX y KON: es la misma medicion de
-- 11.5, pero ahora dentro de una partida NUESTRA y no de la demo.
--
-- QUE DEJA
-- ========
--   navega/*.png        12 capturas
--   navega/diario.txt   teclas, frames y el DSP en cada captura
--
-- ARRANQUE (si Mesen2 GUI esta abierto, NO arranca en modo consola):
--   Mesen.exe --testrunner spc_navega.lua "smash.sfc" --timeout=200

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

local frames = 0
local capturas = 0

-- Pulsaciones: [inicio, fin] inclusive, dentro de inputPolled
local pulsaciones = {
  { 700, 720, "titulo -> menu" },
  { 950, 970, "elegir Exhibition" },
  { 1200, 1220, "pantalla 2" },
  { 1500, 1520, "pantalla 3" },
  { 1800, 1820, "pantalla 4" },
}

local capturar = { 780, 900, 1050, 1150, 1300, 1400, 1550, 1650, 1850, 1950, 2300, 2800 }

local function dsp(dir)
  return emu.read(dir, emu.memType.spcDspRegisters)
end

local function en_encuesta()
  for i, p in ipairs(pulsaciones) do
    if frames >= p[1] and frames <= p[2] then
      pcall(function() emu.setInput({ ["start"] = true }, 0) end)
      -- solo la primera frame de cada pulsacion, para no rellenar el diario
      if frames == p[1] then
        ap("PULSA start  frame=" .. (tonumber(emu.getState()["frameCount"]) or 0) ..
            "  motivo=" .. p[3])
      end
      return
    end
  end
  -- en el resto de frames se suelta expresamente, para que un 'start' largo
  -- no se lea como repetido (edge detection del juego)
  pcall(function() emu.setInput({}, 0) end)
end

emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)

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
    ap(string.format(
      "CAPTURA %02d frame=%d %d bytes  ENVX=%d,%d,%d,%d,%d,%d,%d,%d KON=$%02X MVOL=%d/%d (%s)",
      capturas, f, #png,
      dsp(0x08), dsp(0x18), dsp(0x28), dsp(0x38),
      dsp(0x48), dsp(0x58), dsp(0x68), dsp(0x78),
      dsp(0x4C), dsp(0x0C), dsp(0x1C), motivo))
  end
end

local function por_frame()
  frames = frames + 1
  for _, m in ipairs(capturar) do
    if frames == m then captura("frame " .. m) end
  end
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
