-- tipovram3.lua - TIPO 1 vs TIPO 21: son la misma memoria?
--
-- El test de corrupcion (tipovram2) dice que la VRAM es el tipo 21, pero
-- los primeros bytes del tipo 1 y del 21 eran IDENTICOS, lo que cabe ser:
--   a) dos memorias distintas que empiezan igual (raro), o
--   b) el 1 es un espejo de SOLO LECTURA del 21 (escribir en 1 no hace
--      nada, y por eso la corrupcion salio sin efecto).
-- Para distinguirlas: se vuelcan las DOS en el MISMO frame, se escribe en
-- el 21, y se vuelven a volcar.  Si el 1 cambia al mismo tiempo, eran la
-- misma (y el volcado de VRAM si que era valido).  Si el 1 no cambia, son
-- memorias distintas.
--
-- ARRANQUE:
--   Mesen.exe --testrunner tipovram3.lua "smash.sfc" --timeout=30

local carpeta = emu.getScriptDataFolder()
local DIR = 0x4800
local N = 4096

local lineas = {}
local function ap(s)
  lineas[#lineas + 1] = s
  print(s)
  local h = io.open(carpeta .. "/tipovram3.txt", "w")
  if h then h:write(table.concat(lineas, "\n")); h:write("\n"); h:close() end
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

local function guardar(nombre, cuerpo)
  local h = io.open(carpeta .. "/" .. nombre, "wb")
  if h then h:write(cuerpo); h:close() end
end

local frames = 0
local fase = 1

local function por_frame()
  frames = frames + 1

  if frames == 900 and fase == 1 then
    fase = 2
    guardar("t1_antes.bin", lee(0, 65536, 1))
    guardar("t21_antes.bin", lee(0, 65536, 21))
    ap("volcado ANTES de escribir (tipo 1 y tipo 21)")
    return true
  end

  if frames == 910 and fase == 2 then
    fase = 3
    local partes = {}
    for ini = 1, N, 256 do
      local buf = {}
      for i = ini, math.min(ini + 255, N) do
        buf[#buf + 1] = (i - 1) % 256
      end
      partes[#partes + 1] = string.char(table.unpack(buf))
    end
    local cuerpo = table.concat(partes)
    for i = 0, N - 1 do
      local ok, err = pcall(emu.write, DIR + i, cuerpo:byte(i + 1), 21)
      if not ok then
        ap("emu.write tipo 21 FALLA: " .. tostring(err))
        return false
      end
    end
    ap(string.format("escritos %d bytes en tipo 21 @ 0x%04X", N, DIR))
    return true
  end

  if frames == 920 and fase == 3 then
    fase = 4
    guardar("t1_despues.bin", lee(0, 65536, 1))
    guardar("t21_despues.bin", lee(0, 65536, 21))
    ap("volcado DESPUES de escribir en el tipo 21")
    ap("hecho")
    return false
  end

  return true
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
