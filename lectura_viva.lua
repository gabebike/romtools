-- lectura_viva.lua - SON VIVAS LAS LECTURAS? (VRAM/OAM/CGRAM entre pantallas)
--
-- Correccion: emu.write NO llega al PPU en este Mesen (prueba_viva: ni
-- CGRAM ni OAM ni VRAM cambian la pantalla al escribirlas; los "efectos"
-- vistos antes eran la transicion natural del titulo).  Eso deja una duda
-- gorda sobre las LECTURAS: el volcado de VRAM (tipo 21) ¿es la VRAM que
-- usa el PPU o una copia muerta?
--
-- La pantalla de titulo hace una transicion (wipe diagonal) hacia el frame
-- ~1140 y despues muestra OTRA pantalla.  Si el tipo 21 es la VRAM viva,
-- el volcado de despues del wipe TIENE que ser distinto del de antes con
-- la estructura de una subida de datos; si es una copia muerta, sera
-- IDENTICO byte a byte aunque la pantalla haya cambiado entera.
--
-- Salida: vram_900/1050/1160/1300.bin, cgram_*.bin, oam_*.bin, cap_*.png
--
-- ARRANQUE:
--   Mesen.exe --testrunner lectura_viva.lua "smash.sfc" --timeout=45

local carpeta = emu.getScriptDataFolder()
local MOMENTOS = { 900, 1050, 1160, 1300 }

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

local function por_frame()
  frames = (frames or 0) + 1
  for i, m in ipairs(MOMENTOS) do
    if frames == m then
      guardar(string.format("vram_%d.bin", m), lee(0, 65536, 21))
      guardar(string.format("cgram_%d.bin", m), lee(0, 512, 19))
      guardar(string.format("oam_%d.bin", m), lee(0, 544, 18))
      local ok, png = pcall(function() return emu.takeScreenshot() end)
      if ok and type(png) == "string" then
        guardar(string.format("cap_%d.png", m), png)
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

frames = 0
emu.addEventCallback(por_frame, emu.eventType.endFrame)
