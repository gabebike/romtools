-- barrido_dirs.lua - QUE DIRECCIONES DE VRAM VIVEN? (barrido por efecto)
--
-- En la pantalla de titulo (estatica salvo el parpadeo), se recorre la VRAM
-- entera por regiones de 2 KB y se hacen DOS escrituras por region, con
-- captura antes/despues y restauracion:
--
--   fase sweep:  region entera a 0xFF.  Toda region viva (mapa o chr de una
--                capa visible) cambia la pantalla; las muertas, no.
--   fase quart:  la region se rellena por CUARTOS con las entradas 0x0000,
--                0x0001, 0x0002 y 0x0003.  Si la region ES un mapa, la
--                pantalla se parte en cuatro texturas distintas y la FORMA
--                de ese cambio (bandas horizontales, laterales, etc.)
--                revela la orientacion y el stride del mapa.  Si es chr,
--                el cambio sale disperso por donde se usan los tiles.
--
-- No se supone nada de getState(): esto decide donde esta cada cosa por
-- efecto puro.
--
-- ARRANQUE:
--   Mesen.exe --testrunner barrido_dirs.lua "smash.sfc" --timeout=120

local carpeta = emu.getScriptDataFolder()
local TIPO = 21
local TAM = 0x800              -- 2 KB por region
local NREG = 32                -- 32 regiones = 64 KB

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
      args[i] = emu.read(actual + i - 1, TIPO)
    end
    partes[#partes + 1] = string.char(table.unpack(args))
    actual = actual + trozo
    pendiente = pendiente - trozo
  end
  return table.concat(partes)
end

local function escribe(dir, cuerpo)
  for i = 0, #cuerpo - 1 do
    local ok = pcall(emu.write, dir + i, cuerpo:byte(i + 1), TIPO)
    if not ok then
      ap("  emu.write FALLA en " .. tostring(dir + i))
      return false
    end
  end
  return true
end

local function captura(nombre)
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if ok and type(png) == "string" then
    guardar(nombre, png)
  else
    ap("  captura FALLA: " .. nombre)
  end
end

-- relleno de cuartos: cuatro entradas distintas por region
local CUARTOS = string.rep(string.char(0x00, 0x00), 0x200)
  .. string.rep(string.char(0x01, 0x00), 0x200)
  .. string.rep(string.char(0x02, 0x00), 0x200)
  .. string.rep(string.char(0x03, 0x00), 0x200)

local originales = {}
local ops = {}

local function op(fn) ops[#ops + 1] = fn end
local function hueco(n) for _ = 1, n do op(function() end) end end

-- captura base
op(function() captura("base.png") end)
hueco(2)

for r = 0, NREG - 1 do
  local reg = r
  op(function()
    originales[reg] = lee(reg * TAM, TAM)
    escribe(reg * TAM, string.rep(string.char(0xFF), TAM))
  end)
  hueco(2)
  op(function() captura(string.format("sweep_%02d.png", reg)) end)
  hueco(1)
  op(function() escribe(reg * TAM, originales[reg]) end)
  hueco(2)
end

for r = 0, NREG - 1 do
  local reg = r
  op(function()
    if not originales[reg] then originales[reg] = lee(reg * TAM, TAM) end
    escribe(reg * TAM, CUARTOS)
  end)
  hueco(2)
  op(function() captura(string.format("quart_%02d.png", reg)) end)
  hueco(1)
  op(function() escribe(reg * TAM, originales[reg]) end)
  hueco(2)
end

ap("barrido listo: " .. #ops .. " ops")

-- captura final de control: si sale negra, la pantalla ya habia cambiado
op(function() captura("fin.png") end)

-- el barrido empieza en el frame 880: es la ventana MEDIDA de la pantalla de
-- titulo (titul.lua la captura bien en el 916 y pruebas_capas en ~910-965).
-- Con espera 1200 las capturas salian negras: la pantalla ya habia cambiado.
local ESPERA = 880
local paso = 0
local frames = 0
local function por_frame()
  frames = frames + 1
  if frames < ESPERA then return true end
  paso = paso + 1
  local f = ops[paso]
  if f then f() else return false end
  return true
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
