-- spc_saca.lua - VUELCA FICHEROS .spc DEL AUDIO DEL ROM.
--
-- POR QUE ESTE SCRIPT
-- ===================
-- El port necesita la musica y los efectos del original, y la forma fiel de
-- sacarlos del ROM es la APU del SNES (SPC700 + DSP). Un fichero .spc es la
-- foto completa de esa APU: si se guarda en el momento en que suena una
-- cancion, un reproductor SPC la reproduce igual que el juego.
--
-- LO QUE NECESITA UN .spc Y DE DONDE SALE (nada supuesto)
-- ======================================================
--   0x00-0x20  33 B firma "SNES-SPC700 Sound File Data v0.30"
--   0x21-0x22   2 B 26, 26   /  0x23 = 27 (27: no hay etiqueta ID666)
--   0x24        1 B version menor (30)
--   0x25-0x2B   PC, A, X, Y, PSW, SP   -> emu.getState(): "spc.pc"/"spc.a"/etc
--   0x100      64 KB de RAM de la APU -> emu.read(0, emu.memType.spcRam)
--   0x10100    128 registros DSP      -> emu.read(0, emu.memType.spcDspRegisters)
--   0x101C0    64 B de RAM extra       -> los 64 ultimos de spcRam ($FFC0-$FFFF)
--
-- Los registros NO se suponen: los volco spc_recon.lua leyendolos del propio
-- emu, y los offsets los confirma el codigo de Mesen2 que LEE .spc
-- (Core/SNES/SpcFileData.h: 0x25 = PC, 0x100 = RAM, 0x10100 = DSP,
-- 0x101C0 = RAM extra). La estructura completa sale de la wiki del formato
-- (wiki.superfamicom.org, "SPC and RSN File Format").
--
-- LA FIRMA SE COMPROBO AQUI, NO SE SUPUSO
-- ===========================================
-- La primera version escribio "SNES-APUv7.10" y spc-converter rechazo los 30
-- ficheros con "Not an SPC file": solo mira los primeros 27 bytes
-- ('SNES-SPC700 Sound File Data') y que el fichero pase de 0x10180 bytes.
-- Con eso arreglada, spc-tag fallo con "Invalid SPC file." exigiendo los 33
-- bytes completos: 'SNES-SPC700 Sound File Data v0.30'. Dos herramientas, dos
-- comprobaciones, y la union es exactamente la firma de la wiki del formato.
--
-- EL ORDEN DE LOS ARGUMENTOS NO ES EL DEL C++
-- ==========================================
-- La API de Mesen2 lee los argumentos DEL FINAL DE LA PILA hacia arriba
-- (Core/Debugger/LuaCallHelper.cpp: todo se hace con lua -1 y lua_pop), o sea
-- que la funcion de callback va PRIMERO y los parametros despues, al reves de
-- como aparecen en el C++. Descubierto fallando dos veces, no supuesto:
--   emu.addEventCallback(fn, tipo)       -> vale
--   emu.addEventCallback(tipo, fn)       -> "callback function could not be found"
--
-- Las claves de emu.getState() son PLANAS, con puntos: st["spc.pc"], no
-- st.spc.pc. En la primera version esto dejo los .spc en 0 bytes, y solo se
-- vio porque el vuelco iba dentro de pcall y escribia el error en error.txt.
--
-- CUANDO VUELCA
-- =============
-- Cada VUELCO frames guarda un .spc distinto, numerado. Asi se captura la
-- musica de la pantalla de anuncio, la del partido, la de victoria... sin tener
-- que ir a una concreta a ciegas: despues se convierten todos y se quedan los
-- distintos.
--
-- POR QUE SE LEE LA RAM ENTERA EN UN SOLO FRAME
-- =============================================
-- La RAM y los registros tienen que ser del MISMO instante: si se leye la RAM
-- en trozos repartidos por varios frames, saldria una mezcla de dos momentos
-- y la cancion se romperia.
--
-- TODO VA ENVUELTO EN pcall
-- =========================
-- En la primera version un error dentro del callback dejaba los .spc en 0
-- bytes y no se veia ni una pista de por que. Ahora cada vuelco va en pcall y
-- cualquier error queda escrito en error.txt con su frame.
--
-- SALIDA (R:\Documents\Mesen2\LuaScriptData\spc_saca\cancion_NNNN.spc)
--
-- ARRANQUE (ojo: si Mesen2 ya esta abierto, el segundo proceso se lo pasa al
-- primero y NO arranca en modo consola; hay que cerrarlo antes):
--
--   Mesen.exe --testrunner spc_saca.lua "smash.sfc" --timeout=200

local carpeta = emu.getScriptDataFolder()
local RAM = emu.memType.spcRam
local DSP = emu.memType.spcDspRegisters

print("spc_saca: cargado, carpeta = " .. carpeta)

local PRIMER_FRAME = 300      -- el juego tarda unos segundos en asentarse
local VUELCO = 300            -- 300 frames = 6 s de juego
local TOTAL = 30              -- 30 vuelcos = 3 minutos

local frames = 0
local hechos = 0

-- os.clock puede no estar en la Lua que embebe Mesen2; si no esta, se cuenta
-- por frames (300 frames = 6 s).
local reloj = (os and os.clock) or function() return frames / 50 end

-- Lee n bytes por memoria y los devuelve en una cadena, en trozos de 256, que
-- es un numero de argumentos que no le hace cosquillas a string.char.
--
-- OJO (aqui estuvo el fallo de la primera version): hay que leer
-- emu.read(actual + i - 1, tipo), SUMANDO i. Sin sumarlo se lee la misma
-- direccion 256 veces y el resultado es un bloque de 256 bytes todos iguales:
-- la RAM salia en bloques constantes (0x01, 0x20...) y los 128 registros del
-- DSP salian todos al valor que hay en la direccion 0. Eso fue lo que dejo 24
-- de 30 .spc con "SPC emulation error" al reproducirlos.
local function lee_memoria(dir, n, tipo)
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

-- Cabecera de 0x100 bytes con la firma y los registros del CPU de la APU.
local function cabecera(st)
  local b = {}
  for i = 1, 0x100 do b[i] = 0 end
  -- firma estandar de 33 bytes: "SNES-SPC700 Sound File Data v0.30", ocupa
  -- los offsets 0x00-0x20, o sea los indices 1-33 (Lua cuenta desde 1)
  local sig = "SNES-SPC700 Sound File Data v0.30"
  for i = 1, #sig do b[i] = string.byte(sig, i) end
  -- offsets 0x21, 0x22 = 26, 26; offset 0x23 = 27 ("no hay etiqueta ID666",
  -- asi no hay que inventar titulos ni duraciones); offset 0x24 = 30 (version
  -- menor). En indices: 0x22, 0x23, 0x24, 0x25.
  b[0x22] = 26
  b[0x23] = 26
  b[0x24] = 27
  b[0x25] = 30
  -- de aqui en adelante, los registros del SPC700: offsets 0x25-0x2B
  b[0x26] = st["spc.pc"] % 256
  b[0x27] = math.floor(st["spc.pc"] / 256) % 256
  b[0x28] = st["spc.a"]
  b[0x29] = st["spc.x"]
  b[0x2A] = st["spc.y"]
  b[0x2B] = st["spc.ps"]
  b[0x2C] = st["spc.sp"]
  return string.char(table.unpack(b))
end

local function apunta(linea)
  local m = io.open(carpeta .. "/vuelcos.txt", "a")
  if m then m:write(linea .. "\n"); m:close() end
end

local function vuelco()
  hechos = hechos + 1

  local t0 = reloj()
  local st = emu.getState()
  local ram = lee_memoria(0, 0x10000, RAM)
  local dsp = lee_memoria(0, 128, DSP)
  local t1 = reloj()

  local fichero = string.format("%s/cancion_%04d.spc", carpeta, hechos)
  local h = io.open(fichero, "wb")
  if not h then error("no se pudo abrir " .. fichero) end
  h:write(cabecera(st))
  h:write(ram)
  h:write(dsp)
  h:write(string.rep("\0", 64))                 -- sin uso
  h:write(ram:sub(0xFFC0 + 1, 0x10000))         -- RAM extra ($FFC0-$FFFF)
  h:close()
  local t2 = reloj()

  apunta(string.format(
    "%04d  frame=%d  pc=$%04X a=%d x=%d y=%d psw=$%02X sp=$%02X  lectura=%.2fs escritura=%.2fs",
    hechos, frames, st["spc.pc"], st["spc.a"], st["spc.x"], st["spc.y"],
    st["spc.ps"], st["spc.sp"], t1 - t0, t2 - t1))
end

local function por_frame()
  frames = frames + 1
  if frames < PRIMER_FRAME then return end
  if (frames - PRIMER_FRAME) % VUELCO ~= 0 then return end
  if hechos >= TOTAL then return end

  local ok, err = pcall(vuelco)
  if not ok then
    apunta("ERROR frame " .. frames .. ": " .. tostring(err))
    print("spc_saca ERROR frame " .. frames .. ": " .. tostring(err))
  end
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)

