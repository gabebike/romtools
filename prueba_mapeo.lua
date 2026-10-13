-- prueba_mapeo.lua - COMO MAPEA emu.read/emu.write EN EL TIPO 21?
--
-- Contradiccion medida hoy: tipovram2 (frame ~901) vio vivo 0x4800 con un
-- 0xFF de 256 bytes, y pruebas_capas (frame ~910) vio vivo 0x9000; en cambio
-- el barrido_dirs (frames 881-1400) dice que SOLO viven 0xE800/0xF000/0xF800.
-- El ROM esta verificado identico (SHA256).  O sea: o el mapeo de las
-- direcciones del tipo 21 no es el que se supone, o hay un efecto de momento.
--
-- Este script lo decide con una escritura pequena y verificable: en cada
-- direccion candidata se escribe 0xAA x 16 y se LEE de vuelta, ademas de
-- leer los otros tipos a ver si ven la escritura.  Si leer==escribir, el
-- mapeo es directo y lo que manda es el efecto en pantalla (capturado).
--
-- ARRANQUE:
--   Mesen.exe --testrunner prueba_mapeo.lua "smash.sfc" --timeout=60

local carpeta = emu.getScriptDataFolder()
local DIRS = { 0x0000, 0x1000, 0x4800, 0x9000, 0xE800, 0xF800 }
local OTROS = { 0, 1, 15, 17, 20 }
local N = 16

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
  local args = {}
  for i = 0, n - 1 do
    args[#args + 1] = emu.read(dir + i, tipo)
  end
  return string.char(table.unpack(args))
end

local function hex(s)
  local t = {}
  for i = 1, #s do t[#t + 1] = string.format("%02X", s:byte(i)) end
  return table.concat(t, " ")
end

local function escribe(dir, cuerpo, tipo)
  for i = 0, #cuerpo - 1 do
    local ok = pcall(emu.write, dir + i, cuerpo:byte(i + 1), tipo)
    if not ok then
      ap("  emu.write FALLA en " .. tostring(dir + i) .. " tipo " .. tostring(tipo))
      return false
    end
  end
  return true
end

local function captura(nombre)
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if ok and type(png) == "string" then guardar(nombre, png) end
end

local idx = 1
local orig = ""
local frames = 0

local function por_frame()
  frames = frames + 1
  local d = DIRS[idx]
  if d == nil then return false end
  local b = 900 + (idx - 1) * 30

  if frames == b then
    captura(string.format("base_%04X.png", d))
    orig = lee(d, N, 21)
    ap(string.format("--- dir 0x%04X ---", d))
    ap("  tipo21 antes: " .. hex(orig))
    escribe(d, string.rep(string.char(0xAA), N), 21)
    ap("  tipo21 lee:   " .. hex(lee(d, N, 21)))
    for _, t in ipairs(OTROS) do
      ap(string.format("  tipo%-2d lee:   %s", t, hex(lee(d, N, t))))
    end
    return true
  end

  if frames == b + 10 then
    captura(string.format("aa_%04X.png", d))
    return true
  end

  if frames == b + 12 then
    escribe(d, orig, 21)
    ap("  tipo21 tras restaurar: " .. hex(lee(d, N, 21)))
    idx = idx + 1
    return true
  end

  return true
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
