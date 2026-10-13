-- carga_titulo.lua - COMO CARGA EL JUEGO LA PANTALLA DE TITULO? (lectura)
--
-- Correccion importante de esta sesion: emu.write NO llega al PPU (lo
-- demuestra prueba_viva.lua: ni CGRAM, ni OAM, ni VRAM cambian la pantalla
-- al escribirlas).  El metodo de "escribir y mirar" NO sirve.  Lo que si
-- sirve son las LECTURAS: son vivas (la VRAM del frame 1300 difiere en
-- 53348 bytes de la del 900, ver lectura_viva.lua).
--
-- Este script mira al juego CARGAR el titulo: vuelca VRAM, CGRAM y OAM cada
-- 90 frames desde el arranque.  Al diff los volcados consecutivos en
-- Python, cada rango de bytes que cambia es UNA SUBIDA del juego (DMA), con
-- su direccion exacta y su tamano: eso fija donde viven el tilemap, los
-- tiles y las paletas SIN suponer nada, y el orden de las capturas dice
-- que aparece en pantalla en cada momento.
--
-- Salida: vram/cgram/oam_<frame>.bin y cap_<frame>.png en
-- LuaScriptData/carga_titulo/.
--
-- ARRANQUE:
--   Mesen.exe --testrunner carga_titulo.lua "smash.sfc" --timeout=180

local carpeta = emu.getScriptDataFolder()
local MOMENTOS = {}
for m = 90, 900, 90 do MOMENTOS[#MOMENTOS + 1] = m end

local lineas = {}
local function ap(s)
  lineas[#lineas + 1] = s
  print(s)
  local h = io.open(carpeta .. "/log.txt", "w")
  if h then h:write(table.concat(lineas, "\n")); h:write("\n"); h:close() end
end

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

local frames = 0

local function por_frame()
  frames = frames + 1
  for i, m in ipairs(MOMENTOS) do
    if frames == m then
      guardar(string.format("vram_%04d.bin", m), lee(0, 65536, 21))
      guardar(string.format("cgram_%04d.bin", m), lee(0, 512, 19))
      guardar(string.format("oam_%04d.bin", m), lee(0, 544, 18))
      local ok, png = pcall(function() return emu.takeScreenshot() end)
      if ok and type(png) == "string" then
        guardar(string.format("cap_%04d.png", m), png)
      end
      ap("volcado en frame " .. m)
      if i == #MOMENTOS then
        ap("hecho")
        local h = io.open(carpeta .. "/log.txt", "w")
        if h then h:write(table.concat(lineas, "\n")); h:write("\n"); h:close() end
        return false
      end
      return true
    end
  end
  return true
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
