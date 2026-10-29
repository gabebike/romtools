-- capas_solo.lua - QUE CAPA DIBUJA CADA COSA (mascara fija por bloques).
--
-- Por que existe: en el partido la pelota y su sombra NO estan en la OAM
-- (medido en 1200 frames), y hay que saber si son OBJ o una capa BG antes de
-- seguir.  Se pisa $212C (TM) en CADA escritura del juego a $212C y a $2100,
-- con una mascara fija de 20 frames por bloque, y se captura el ultimo frame
-- de cada bloque (asi el retardo de la captura no confunde).
--
-- ARRANQUE: Mesen.exe --testrunner capas_solo.lua "smash.sfc" --timeout=600

local carpeta = emu.getScriptDataFolder()
local frames = 0
local adaptado = false
local adaptas = 0
local ventana_adapta = nil
local dentro = false
local mascara = nil

-- { desde, hasta, mascara, nombre }
local bloques = {
  { 2760, 2779, 0x1F, "todo" },
  { 2780, 2799, 0x10, "obj" },
  { 2800, 2819, 0x01, "bg1" },
  { 2820, 2839, 0x02, "bg2" },
  { 2840, 2859, 0x04, "bg3" },
  { 2860, 2879, 0x00, "nada" },
}

local pulsaciones = {
  { 700, 720, "start", "titulo -> menu" },
  { 950, 970, "start", "Exhibition" },
  { 1150, 1165, "down", "GAME SELECT: bajar 1" },
  { 1180, 1195, "down", "GAME SELECT: bajar 2 -> Com vs Com" },
}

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
  if adaptado or frames < 1250 or frames > 7050 then return end
  if (frames - 1250) % 150 ~= 0 then return end
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" then return end
  if #png >= 20000 and adaptas < 12 then
    adaptas = adaptas + 1
    ventana_adapta = { frames + 1, frames + 21 }
  elseif #png >= 3000 then
    adaptado = true
    ventana_adapta = nil
    ap("adaptativo: pantalla de juego")
  end
end

local function aplica()
  if mascara and not dentro then
    dentro = true
    pcall(function() emu.write(0x212C, mascara, emu.memType.snesMemory) end)
    dentro = false
  end
end

local bloque_actual = nil

local function por_frame()
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0
  adaptativo()

  -- elige bloque
  local b = nil
  for _, x in ipairs(bloques) do
    if f >= x[1] and f <= x[2] then b = x end
  end
  if b and b ~= bloque_actual then
    bloque_actual = b
    mascara = b[3]
    ap(string.format("frame %d: bloque %s mascara %02X", f, b[4], b[3]))
  end

  if b and f == b[2] then
    local ok, png = pcall(function() return emu.takeScreenshot() end)
    if ok and type(png) == "string" then
      guardar(string.format("capa_%s_f%05d.png", b[4], f), png)
      ap(string.format("frame %d: captura %s (tm=%s)", f, b[4],
        tostring(emu.getState()["ppu.mainScreenLayers"])))
    end
  end

  if f > bloques[#bloques][2] + 4 then
    escribir("listo.txt", "capas_solo completo\n")
    return false
  end
  return false
end

escribir("arrancado.txt", "capas_solo cargada\n")
pcall(function()
  emu.addMemoryCallback(function(addr, valor) aplica() end,
    emu.callbackType.write, 0x212C, 0x212C)
end)
pcall(function()
  emu.addMemoryCallback(function(addr, valor) aplica() end,
    emu.callbackType.write, 0x2100, 0x2100)
end)
emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)
emu.addEventCallback(por_frame, emu.eventType.endFrame)
