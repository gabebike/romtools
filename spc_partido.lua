-- spc_partido.lua - DENTRO DE UN PARTIDO, VOLCAR LA APU DONDE HAY SONIDO.
--
-- POR QUE EXISTE ESTE SCRIPT (y que se ha medido para llegar hasta aqui)
-- =====================================================================
--   1) spc_saca.lua volcaba cada 300 frames a ciegas: 28 de los 30 .spc
--      salian en silencio digital (-inf dBFS), porque el modo atraccion pasa
--      la mayor parte del tiempo mudo.
--   2) spc_mira_sonido.lua midio 1 minuto: ENVX (envolvente real de las 8
--      voces, DSP 0x08+16*v) estuvo a cero en 60 de las 61 muestras.
--   3) spc_pantalla.lua descubrio POR QUE las pulsaciones no hacian nada:
--      emu.setInput("Start") con S mayuscula no hace nada, porque
--      emu.getInput(0) devuelve los nombres en minuscula. Con "start" leido
--      de vuelta = true, el juego avanza: titulo (frame ~500) -> negro de
--      transicion (1300) -> vista de cancha (1500) -> marcador
--      STEVE MARK vs PETER CAROL (1700) -> partido jugando (2099, 4599).
--
-- Ahora si hay gameplay, y en gameplay hay que haber musica. Se vuelca de
-- dos formas a la vez, porque las dos responden a dudas distintas:
--
--   * CADENCIA FIJA (cada 200 frames): si la musica es continua, estas fotos
--     salen todas sonando y en fases distintas del compas, que es lo que
--     hace falta para juntar la cancion entera.
--   * POR ENVX: si el sonido es escaso y esporadico (efectos), la cadencia
--     fija se la puede saltar y esta lo cogea siempre.
--
-- Firmas de la API usadas aqui (todas comprobadas, no supuestas):
--   emu.setInput(tabla, puerto [, subport])   <- LuaApi::SetInput, tabla PRIMERO
--   emu.getState()["frameCount"]              <- no hay emu.getFrameCount
--   emu.read(dir, tipo)                       <- SUMAR el indice, o se lee
--                                                siempre la misma direccion
--
-- QUE DEJA
-- ========
--   partido/*.spc        fotos de la APU, con el frame en el nombre
--   partido/diario.txt   frame, motivo, PC, ENVX, KON y MVOL de cada foto
--
-- ARRANQUE (si Mesen2 GUI esta abierto, NO arranca en modo consola):
--   Mesen.exe --testrunner spc_partido.lua "smash.sfc" --timeout=260

local carpeta = emu.getScriptDataFolder()
local diario = carpeta .. "/diario.txt"
local ruta_spc = carpeta .. "/partido"

local TOTAL = 60           -- maximo de fotos
local MIN_SEPARACION = 20  -- frames minimos entre una foto y la siguiente

local frames = 0
local hechos = 0
local ultimo_vuelco = -9999
local fijos = 0
local por_envx = 0

local function ap(s)
  local h = io.open(diario, "a")
  if h then
    h:write(s)
    h:write("\n")
    h:close()
  end
  print(s)
end

-- Lee n bytes por memoria. OJO: hay que leer emu.read(actual + i - 1):
-- sin sumar i se lee la misma direccion mil veces y sale un bloque de bytes
-- repetidos (asi salieron rotos los primeros 24 .spc).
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

-- Cabecera .spc: 33 bytes de firma + 26/26 + 27 (sin etiqueta ID666) + 30,
-- y despues PC,A,X,Y,PSW,SP. Estructura de la wiki "SPC and RSN File Format";
-- los registros salen de emu.getState(), con las claves planas "spc.pc"...
local function cabecera(st)
  local b = {}
  for i = 1, 0x100 do b[i] = 0 end
  local sig = "SNES-SPC700 Sound File Data v0.30"
  for i = 1, #sig do b[i] = string.byte(sig, i) end
  b[0x22] = 26
  b[0x23] = 26
  b[0x24] = 27
  b[0x25] = 30
  b[0x26] = st["spc.pc"] % 256
  b[0x27] = math.floor(st["spc.pc"] / 256) % 256
  b[0x28] = st["spc.a"]
  b[0x29] = st["spc.x"]
  b[0x2A] = st["spc.y"]
  b[0x2B] = st["spc.ps"]
  b[0x2C] = st["spc.sp"]
  return string.char(table.unpack(b))
end

local function dsp(dir)
  return emu.read(dir, emu.memType.spcDspRegisters)
end

local function envx_actual()
  local e = {}
  local sonando = false
  for v = 0, 7 do
    e[v] = dsp(0x08 + v * 16)
    if e[v] ~= 0 then sonando = true end
  end
  return e, sonando
end

local function vuelco(envx, motivo)
  hechos = hechos + 1
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0
  local ram = lee(0, 0x10000, emu.memType.spcRam)
  local dspDatos = lee(0, 128, emu.memType.spcDspRegisters)
  local nombre = string.format("%s/%02d_f%05d_%s.spc", ruta_spc, hechos, f, motivo)
  local h = io.open(nombre, "wb")
  if h then
    h:write(cabecera(st))
    h:write(ram)
    h:write(dspDatos)
    h:write(string.rep("\0", 64))
    h:write(ram:sub(0xFFC0 + 1, 0x10000))
    h:close()
  end
  ap(string.format(
    "VUELCO %02d frame=%d motivo=%s PC=$%04X ENVX=%d,%d,%d,%d,%d,%d,%d,%d KON=$%02X MVOL=%d/%d",
    hechos, f, motivo, st["spc.pc"],
    envx[0], envx[1], envx[2], envx[3], envx[4], envx[5], envx[6], envx[7],
    dsp(0x4C), dsp(0x0C), dsp(0x1C)))
end

local soltado = true

local function pulsa(boton)
  local t = {}
  t[boton] = true
  local ok, err = pcall(function() emu.setInput(t, 0) end)
  if not ok then
    ap("setInput fallo: " .. tostring(err))
    return false
  end
  local ok2, leido = pcall(function() return emu.getInput(0) end)
  local estado = "?"
  if ok2 and type(leido) == "table" then estado = tostring(leido[boton]) end
  ap("PULSA '" .. boton .. "' frame=" ..
      (tonumber(emu.getState()["frameCount"]) or 0) ..
      " leido de vuelta=" .. estado)
  return estado == "true"
end

local function suelta()
  pcall(function() emu.setInput({}, 0) end)
end

-- Los mismos Start que en spc_pantalla.lua, que es el unico recorrido que se
-- ha VISTO llegar al partido (capturas 004-006: negro 1300, cancha 1500,
-- marcador 1700). Titulo -> menu -> partido.
local marcas_start = { 600, 800, 1000, 1200, 1400, 1600 }

-- Cadencia fija a partir de que el partido ya esta en marcha
local PRIMER_FIJO = 1800
local PASO_FIJO = 200
local ULTIMO_FIJO = 6600

local function por_frame()
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0

  for _, m in ipairs(marcas_start) do
    if frames == m then pulsa("start"); soltado = false end
  end
  if not soltado then
    for _, m in ipairs(marcas_start) do
      if frames == m + 10 then suelta(); soltado = true end
    end
  end

  local envx, sonando = envx_actual()
  local desde_ultimo = frames - ultimo_vuelco

  -- 1) cadencia fija, sin pedir permiso a ENVX
  if f >= PRIMER_FIJO and f <= ULTIMO_FIJO
      and (f - PRIMER_FIJO) % PASO_FIJO == 0
      and desde_ultimo >= MIN_SEPARACION and hechos < TOTAL then
    ultimo_vuelco = frames
    fijos = fijos + 1
    vuelco(envx, "cada200")
  -- 2) y ademas, cualquier frame con envolvente (limitado: si no, rellenaria
  --    las 60 fotos en los primeros segundos y dejaria sin fotos a la
  --    cadencia fija de mas adelante)
  elseif sonando and por_envx < 30
      and desde_ultimo >= MIN_SEPARACION and hechos < TOTAL then
    ultimo_vuelco = frames
    por_envx = por_envx + 1
    vuelco(envx, "envx")
  end

  if frames == 7200 then
    ap("")
    ap(string.format(
      "RESUMEN: %d frames, %d fotos (%d por cadencia, %d por envx)",
      f, hechos, fijos, por_envx))
  end
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
