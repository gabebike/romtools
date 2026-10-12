-- tipovram.lua - CUAL DE LOS TIPOS DE 64 KB ES LA VRAM DE VERDAD?
--
-- Por que existe: tipos_memoria.lua descubrio que hay DOS (o mas) tipos de
-- 64 KB, y que el que usa spc_pistas.lua (el 1) cambia de contenido entre
-- corridas, que es lo que no hace la VRAM de una pantalla quieta.  Este
-- script lo decide MIDIENDO, no suponiendo: la VRAM es donde el PPU busca
-- los tiles, asi que si se escribe un patron conocido en la VRAM por una
-- direccion de mapa tipica, ese patron ha de aparecer en UN SOLO tipo.
--
-- Que hace, en 120 frames (dos segundos de pantalla quieta, la de titulo):
--   1. volcar los tipos 0,1,14,15,17,20,21
--   2. escribir 64 bytes de patron (0xA5,0x5A,contador) en la VRAM por la
--      via de escritura del PPU (VMAIN 2115 + VMADDL/H 2116/7 + VMDATAL/H
--      2118/9) en la direccion 0x1000
--   3. volver a volcar y ver en que tipo ha aparecido el patron
--
-- El que aparezca es la VRAM.  MEDIR, no suponer.
--
-- ARRANQUE:
--   Mesen.exe --testrunner tipovram.lua "smash.sfc" --timeout=20

local carpeta = emu.getScriptDataFolder()
local TIPOS = { 0, 1, 14, 15, 17, 20, 21 }
local DIR = 0x1000
local N = 64

local lineas = {}
local function ap(s)
  lineas[#lineas + 1] = s
  print(s)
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

local antes = {}
local fase = 0
local frames = 0

local function volcar(prefijo)
  for _, t in ipairs(TIPOS) do
    antes[t] = lee(0, 65536, t)
  end
  ap(prefijo .. " volcados tipos " .. table.concat(TIPOS, ","))
end

local function escribe_vram()
  -- VMAIN = 0x2115: incremento de 1 palabra tras escribir HIGH (0x80)
  emu.write(0x2115, 0x80, 0)
  -- VMADDL/H = 0x2116/0x2117: direccion de VRAM en palabras
  local palabra = math.floor(DIR / 2)
  emu.write(0x2116, palabra % 256, 0)
  emu.write(0x2117, math.floor(palabra / 256) % 256, 0)
  for i = 0, N - 1, 2 do
    -- VMDATAL 0x2118, VMDATAH 0x2119
    emu.write(0x2118, (0xA5 + i) % 256, 0)
    emu.write(0x2119, (0x5A + i) % 256, 0)
  end
  ap(string.format("patron escrito en VRAM 0x%04X (%d bytes)", DIR, N))
end

local function por_frame()
  frames = frames + 1
  if frames == 10 then
    volcar("ANTES")
  elseif frames == 60 then
    escribe_vram()
  elseif frames == 90 then
    local total = 0
    for _, t in ipairs(TIPOS) do
      local desp = lee(0, 65536, t)
      local d = 0
      for i = 1, #desp do
        if desp:byte(i) ~= antes[t]:byte(i) then d = d + 1 end
      end
      local en = desp:find(string.char(0xA5), 1, true) ~= nil
      ap(string.format("  tipo %2d: %d bytes cambiados%s", t, d,
        en and "  (contiene A5 -> CANDIDATA)" or ""))
      total = total + d
    end
    ap("hecho")
    local h = io.open(carpeta .. "/tipovram.txt", "w")
    if h then h:write(table.concat(lineas, "\n")) h:write("\n") h:close() end
    return false
  end
  return true
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
