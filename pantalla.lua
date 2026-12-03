-- pantalla.lua - CAPTURAS PERIODICAS DEL PARTIDO (para ver la llamada).
--
-- Por que: la banda 179..204 de getScreenBuffer volcada por traza_outs2
-- sale como franjas verticales (no texto), asi que antes de confiar en la
-- deteccion por blancos hace falta VER la pantalla real.  Se guardan PNGs
-- cada N frames desde que el adaptativo detecta pantalla de juego.
--
-- ARRANQUE:
--   Mesen.exe --testrunner pantalla.lua "<rom>" --timeout=1800
-- SALIDA: p_<frame>.png en la carpeta del script.

local carpeta = emu.getScriptDataFolder()
local frames = 0
local capturando = false
local n_png = 0
local CADA = 120

local pulsaciones = {
  { 700, 720, "start", "titulo -> menu" },
  { 950, 970, "start", "Exhibition" },
  { 1150, 1165, "down", "GAME SELECT: bajar 1" },
  { 1180, 1195, "down", "GAME SELECT: bajar 2 -> Com vs Com" },
}
local ADAPTA_DESDE, ADAPTA_HASTA, ADAPTA_PASO = 1250, 7050, 150
local ADAPTA_TOPE = 12
local adaptas = 0
local adaptado = false
local ventana_adapta = nil

local function escribir(nombre, texto, modo)
  local h = io.open(carpeta .. "/" .. nombre, modo or "w")
  if h then h:write(texto); h:close(); return true end
  return false
end

local function ap(s)
  escribir("diario.txt", s .. "\n", "a")
  print(s)
end

local function guardar(nombre, cuerpo)
  local h = io.open(carpeta .. "/" .. nombre, "wb")
  if h then h:write(cuerpo); h:close(); return true end
  return false
end

local function en_encuesta()
  for _, p in ipairs(pulsaciones) do
    if frames >= p[1] and frames <= p[2] then
      pcall(function() emu.setInput({ [p[3]] = true }, 0) end)
      return
    end
  end
  if ventana_adapta and frames >= ventana_adapta[1] and frames <= ventana_adapta[2] then
    pcall(function() emu.setInput({ ["start"] = true }, 0) end)
    return
  end
  pcall(function() emu.setInput({}, 0) end)
end

local function adaptativo()
  if adaptado or capturando or frames < ADAPTA_DESDE or frames > ADAPTA_HASTA then return end
  if (frames - ADAPTA_DESDE) % ADAPTA_PASO ~= 0 then return end
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" then return end
  local tam = #png
  if tam >= 20000 and adaptas < ADAPTA_TOPE then
    adaptas = adaptas + 1
    ventana_adapta = { frames + 1, frames + 21 }
  elseif tam >= 3000 then
    adaptado = true
    ventana_adapta = nil
    ap("partido detectado en frame=" .. frames)
  end
end

local function por_frame()
  frames = frames + 1
  adaptativo()
  if adaptado and not capturando then
    capturando = true
    ap("capturas cada " .. CADA .. " frames")
  end
  if capturando and frames % CADA == 0 then
    local ok, png = pcall(function() return emu.takeScreenshot() end)
    if ok and type(png) == "string" and #png > 500 then
      local nom = string.format("p_%06d.png", frames)
      if guardar(nom, png) then
        n_png = n_png + 1
        ap("png " .. nom .. " (" .. #png .. " B)")
      end
    end
    if n_png >= 80 then
      ap("fin: " .. n_png .. " capturas")
      emu.stop()
    end
  end
end

emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)
emu.addEventCallback(por_frame, emu.eventType.endFrame)
