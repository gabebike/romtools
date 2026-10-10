-- spc_partido.lua - LLEGAR AL PARTIDO Y VOLCAR LA APU DONDE SUENA
--
-- CADENA DE MEDICIONES QUE LLEGA HASTA AQUI (HALLAZGOS 11.4-11.6)
-- ==============================================================
--   1) Los nombres del mando son MINUSCULA: emu.getInput(0) devuelve
--      `a b down l left r right select start up x y`; "Start" se ignora sin
--      dar error.
--   2) El estado NO persiste de un frame al siguiente: escrito en el 699, en
--      el 700 ya es false.  La causa esta en
--      BaseControlManager::UpdateInputState():
--
--          device->ClearState();          // nos deja el mando en vacio
--          device->SetStateFromInput();   // teclado real: nada
--          _emu->ProcessEvent(EventType::InputPolled, _cpuType);  // <- AQUI
--
--      O sea que todo lo que se escribe en `endFrame` lo borra ese refresco
--      ANTES de que el juego lea el joypad.  Prueba dura: con 'start'
--      mantenido del 700 al 1400 escrito en endFrame, la pantalla hacia
--      EXACTAMENTE lo mismo que sin mando (spc_sin_mando.lua).
--   3) Escribiendo dentro de `emu.eventType.inputPolled` si llega: en el
--      frame 849 ya sale el menu.  Y la secuencia, vista con capturas en
--      spc_navega.lua, es esta:
--
--          779  menu      Exhibition / Tournament / Option   (cursor en Exhibition)
--          950  -> 1049 negro
--          1149 GAME SELECT    "Choose combination"   1P vs Com (arriba)
--          1299 PLAYER SELECT  "Choose character"     cursor en MIKE
--          1549 PLAYER SELECT  con MIKE elegido
--          1849 COURT SELECT   "Select court"         9 pistas
--
--      spc_navega se quedo AHI porque dejo de apretar: COURT SELECT seguia
--      en el frame 2799.  La corrida siguiente llego mas lejos y destapo
--      OTRA pantalla que nadie habia visto: SET SELECT («Choose how many
--      sets to play»), 21323 bytes, donde tambien se quedo.  Asi que la
--      ultima parte de la navegacion es ADAPTATIVA: se mide el tamano del
--      PNG y se aprieta mientras siga midiendo pantalla de menu; en cuanto
--      aparece una pantalla de juego se PARA, que un Start ahi lo pausaria.
--
-- POR QUE SE VUELCA DE DOS FORMAS
-- ===============================
--   * CADENCIA FIJA (cada 200 frames): si la musica es continua, esas fotos
--     salen todas sonando y en fases distintas del compas, que es lo que hace
--     falta para juntar la cancion entera.
--   * POR ENVX: si el sonido es escaso y esporadico, la cadencia fija se la
--     puede saltar y esta lo cogea siempre (limitada a 25, para no rellenar
--     las fotos y dejar sin nada a la cadencia).
--
-- Ya hay musica medida en los menues: ENVX=127,10,127,123,122,127 en el frame
-- 1300 (cinco voces a la vez), contra el modo atraccion, que esta mudo
-- (11.5: 28 de 29 wavs en silencio digital).
--
-- Firmas de la API usadas (medidas, no supuestas; ver 11.3):
--   emu.setInput(tabla, puerto [, subport])   tabla PRIMERA (pila de fin)
--   emu.addEventCallback(fn, tipo)            callback PRIMERO
--   emu.getState()["frameCount"]              no hay emu.getFrameCount
--   emu.read(dir, tipo)                       SUMAR el indice, o se lee
--                                             siempre la misma direccion (11.2)
--   emu.takeScreenshot()                      devuelve los bytes PNG
--
-- QUE DEJA
-- ========
--   partido/*.spc        fotos de la APU, con el frame en el nombre
--   partido/diario.txt   teclas, frame, motivo, PC, ENVX, KON y MVOL
--
-- ARRANQUE (si Mesen2 GUI esta abierto, NO arranca en modo consola):
--   Mesen.exe --testrunner spc_partido.lua "smash.sfc" --timeout=700

local carpeta = emu.getScriptDataFolder()
local diario = carpeta .. "/diario.txt"
local ruta_spc = carpeta .. "/partido"

local TOTAL = 60           -- maximo de fotos
local MIN_SEPARACION = 30  -- frames minimos entre una foto y la siguiente
local MAX_POR_ENVX = 25    -- de las 60, como mucho 25 por ENVX

local frames = 0
local hechos = 0
local ultimo_vuelco = -9999
local fijos = 0
local por_envx = 0
local capturas = 0

local function ap(s)
  local h = io.open(diario, "a")
  if h then
    h:write(s)
    h:write("\n")
    h:close()
  end
  print(s)
end

-- Lee n bytes por memoria.  OJO: hay que leer emu.read(actual + i - 1):
-- sin sumar i se lee la misma direccion mil veces y sale un bloque de bytes
-- repetidos (asi salieron rotos los primeros 24 .spc, ver 11.2).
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
-- y despues PC,A,X,Y,PSW,SP.  Estructura de la wiki "SPC and RSN File
-- Format", validada por spc-converter (27 B) y spc-tag (33 B).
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

local function captura(motivo)
  local f = tonumber(emu.getState()["frameCount"]) or 0
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" or #png < 100 then
    ap("CAPTURA FALLIDA frame " .. f .. ": " .. tostring(png))
    return
  end
  capturas = capturas + 1
  local nombre = string.format("%s/%03d_f%05d.png", carpeta, capturas, f)
  local h = io.open(nombre, "wb")
  if h then
    h:write(png)
    h:close()
    ap(string.format("CAPTURA %02d frame=%d %d bytes (%s)", capturas, f, #png, motivo))
  end
end

-- Secuencia medida en spc_navega.lua.  Cada pulsacion dura 20 frames y
-- ENTRE ellas se suelta expressamente, para que el juego vea un flanco de
-- subida y no un boton pegado.
--
-- Pantallas y el tamano de su PNG, MEDIDO en las corridas anteriores (no
-- supuesto).  Es el unico criterio que hay para saber donde se esta cuando
-- dentro del propio script no se puede mirar la imagen:
--
--   10706  menu del titulo    Exhibition / Tournament / Option
--   22695  GAME SELECT        "Choose combination"
--   23415/23417  PLAYER SELECT "Choose character"  (necesita DOS Start)
--   23874  COURT SELECT       "Select court"         9 pistas
--   21323  SET SELECT         "Choose how many sets" 1/3/5 SET MATCH
--     746  negro de transicion
--   10445/4015  cancha y marcador de la demostracion (NO son menus)
--
-- Y ahi salio el fallo de la ultima corrida: COURT SELECT no es la ultima
-- pantalla, hay un SET SELECT detras (el frame 3199 seguia ahi), asi que todos
-- los vuelcos de esa corrida siguieron siendo musica de menu.  Regla nueva,
-- derivada de la tabla:  >= 20000 es menu y se aprieta;  3000..19999 es una
-- pantalla de juego (cancha) y se PARA, porque un Start ahi pausaria el
-- partido;  <= 3000 es negro de transicion y no se hace nada (solo se espera).
local pulsaciones = {
  { 700, 720, "titulo -> menu" },
  { 950, 970, "Exhibition" },
  { 1200, 1220, "GAME SELECT: 1P vs Com" },
  { 1500, 1520, "PLAYER SELECT 1: MIKE" },
  { 1900, 1920, "PLAYER SELECT 2: confirmar" },
}

local capturar = { 780, 1150, 1350, 1650, 2050, 2350, 2650, 2950, 3300, 4000, 5200, 6600 }

-- Adaptativo: franjas para apretar mientras la pantalla siga siendo de menu.
-- Tope de 10 por si la regla se equivoca alguna vez.
local ADAPTA_DESDE, ADAPTA_HASTA, ADAPTA_PASO = 2150, 6050, 150
local ADAPTA_TOPE = 10
local adaptas = 0
local adaptado = false

local PRIMER_FIJO = 3200
local PASO_FIJO = 200
local ULTIMO_FIJO = 10400
local ventana_adapta = nil

local function en_encuesta()
  for _, p in ipairs(pulsaciones) do
    if frames >= p[1] and frames <= p[2] then
      pcall(function() emu.setInput({ ["start"] = true }, 0) end)
      if frames == p[1] then
        ap("PULSA start  frame=" .. (tonumber(emu.getState()["frameCount"]) or 0) ..
            "  motivo=" .. p[3])
      end
      return
    end
  end
  if ventana_adapta and frames >= ventana_adapta[1] and frames <= ventana_adapta[2] then
    pcall(function() emu.setInput({ ["start"] = true }, 0) end)
    if frames == ventana_adapta[1] then
      ap("PULSA start  frame=" .. (tonumber(emu.getState()["frameCount"]) or 0) ..
          "  motivo=adaptativo, la pantalla sigue siendo de menu")
    end
    return
  end
  pcall(function() emu.setInput({}, 0) end)
end

emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)

-- Mide la pantalla cada ADAPTA_PASO frames y aprieta start mientras sea de
-- menu (>= 20000 bytes).  Los umbrales no se inventan: salen de la tabla de
-- tamaños medidos de arriba.  En cuanto aparece una pantalla de juego
-- (3000..19999, la cancha) se deja de apretar para no pausar el partido, y un
-- negro de transicion (<= 3000) solo se espera, no corta la navegacion.
local function adaptativo()
  if adaptado or frames < ADAPTA_DESDE or frames > ADAPTA_HASTA then return end
  if (frames - ADAPTA_DESDE) % ADAPTA_PASO ~= 0 then return end

  local f = tonumber(emu.getState()["frameCount"]) or 0
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" then
    ap("adaptativo: captura fallida frame " .. f .. ": " .. tostring(png))
    return
  end
  local tam = #png

  if tam >= 20000 then
    if adaptas >= ADAPTA_TOPE then
      adaptado = true
      ventana_adapta = nil
      ap("adaptativo: tope de " .. ADAPTA_TOPE .. " pulsaciones -> se para")
      return
    end
    adaptas = adaptas + 1
    ventana_adapta = { frames + 1, frames + 21 }
    ap(string.format(
      "adaptativo frame=%d tam=%d (>=20000, menu) -> aprieta (%d de %d)",
      f, tam, adaptas, ADAPTA_TOPE))
  elseif tam >= 3000 then
    adaptado = true
    ventana_adapta = nil
    ap(string.format(
      "adaptativo frame=%d tam=%d (3000..19999, pantalla de juego) -> SE PARA", f, tam))
  else
    ap(string.format("adaptativo frame=%d tam=%d (negro) -> se espera", f, tam))
  end
end

local function por_frame()
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0

  for _, m in ipairs(capturar) do
    if frames == m then captura("frame " .. m) end
  end

  adaptativo()

  local envx, sonando = envx_actual()
  local desde_ultimo = frames - ultimo_vuelco

  -- Antes de PRIMER_FIJO no se vuelca nada: es el titulo y los menus, y ya
  -- estan volcados en la corrida anterior (60 fotos).  Aquí lo que interesa es
  -- el partido.
  if f >= PRIMER_FIJO and f <= ULTIMO_FIJO
      and (f - PRIMER_FIJO) % PASO_FIJO == 0
      and desde_ultimo >= MIN_SEPARACION and hechos < TOTAL then
    ultimo_vuelco = frames
    fijos = fijos + 1
    vuelco(envx, "cada200")
  elseif f >= PRIMER_FIJO and sonando and por_envx < MAX_POR_ENVX
      and desde_ultimo >= MIN_SEPARACION and hechos < TOTAL then
    ultimo_vuelco = frames
    por_envx = por_envx + 1
    vuelco(envx, "envx")
  end

  if frames == 10700 then
    ap("")
    ap(string.format(
      "RESUMEN: %d frames, %d fotos (%d por cadencia, %d por envx), %d capturas, %d pulsaciones adaptativas",
      f, hechos, fijos, por_envx, capturas, adaptas))
  end
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
