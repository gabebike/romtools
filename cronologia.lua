-- cronologia.lua - SE MOVEN LOS DATOS DURANTE LA PANTALLA DE TITULO?
--
-- Contradiccion medida: a frame ~901, 0xFF en 0x4800 destroza el 60,6 % de
-- la pantalla (tipovram2); a frame ~944, lo mismo no cambia ni un pixel
-- (barrido_dirs), mientras que 0xE800-0xFFFF si vive (a ~1090).  El ROM es
-- identico (SHA256) y el mapeo de emu.write es directo (prueba_mapeo).
--
-- Hipotesis: la pantalla se VE igual pero el juego recoloca sus datos de
-- VRAM mientras esta en el titulo.  Este script corrompe 2 KB a 0xFF en dos
-- regiones (0x4800 y 0xE800) en varios frames de la ventana y captura:
--
--   cron4800_<frame>.png   y   crone800_<frame>.png
--
-- Si 0x4800 deja de hacer dano pasado cierto frame y 0xE800 empieza a
-- hacerlo, los datos se movieron y el volcado de titul.lua (frame 900) no
-- es el de un titulo ya asentado.
--
-- ARRANQUE:
--   Mesen.exe --testrunner cronologia.lua "smash.sfc" --timeout=60

local carpeta = emu.getScriptDataFolder()
local DIRA = 0x4800
local DIRB = 0xE800
local N = 0x800
local FRAMES = { 890, 920, 950, 980, 1010, 1040, 1070 }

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

local function lee(dir, n)
  local partes = {}
  local actual = dir
  local pendiente = n
  while pendiente > 0 do
    local trozo = math.min(pendiente, 256)
    local args = {}
    for i = 1, trozo do
      args[i] = emu.read(actual + i - 1, 21)
    end
    partes[#partes + 1] = string.char(table.unpack(args))
    actual = actual + trozo
    pendiente = pendiente - trozo
  end
  return table.concat(partes)
end

local function escribe(dir, cuerpo)
  for i = 0, #cuerpo - 1 do
    local ok = pcall(emu.write, dir + i, cuerpo:byte(i + 1), 21)
    if not ok then
      ap("  emu.write FALLA en " .. tostring(dir + i))
      return false
    end
  end
  return true
end

local function captura(nombre)
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if ok and type(png) == "string" then guardar(nombre, png) end
end

local orig_a, orig_b = "", ""
local frames = 0

local function por_frame()
  frames = frames + 1

  if frames == 885 then
    orig_a = lee(DIRA, N)
    orig_b = lee(DIRB, N)
    captura("base.png")
    ap("base en 885")
    return true
  end

  for i, f in ipairs(FRAMES) do
    if frames == f then
      escribe(DIRA, string.rep(string.char(0xFF), N))
      ap(string.format("0x%04X destrozado en frame %d", DIRA, f))
      return true
    end
    if frames == f + 8 then
      captura(string.format("cron4800_%04d.png", i))
      return true
    end
    if frames == f + 10 then
      escribe(DIRA, orig_a)
      return true
    end
    if frames == f + 14 then
      escribe(DIRB, string.rep(string.char(0xFF), N))
      return true
    end
    if frames == f + 22 then
      captura(string.format("crone800_%04d.png", i))
      return true
    end
    if frames == f + 24 then
      escribe(DIRB, orig_b)
      ap(string.format("0x%04X restaurado tras frame %d", DIRB, f))
      return true
    end
  end

  if frames == FRAMES[#FRAMES] + 30 then
    ap("hecho")
    return false
  end

  return true
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
