-- spc_menus.lua - VOLCAR LA MUSICA DE LOS MENUS, QUE ES DONDE SUENA
--
-- POR QUE EXISTE ESTE SCRIPT
-- =========================
-- Medido en las corridas anteriores (HALLAZGOS 11.5 y 11.8):
--
--   * La demostracion del modo atraccion esta MUDA: 28 de 29 wavs convertidos
--     en silencio digital, y el partido con 1P vs Com también, con las
--     capturas identicas byte a byte (MD5 FE54B590916A) durante 2000 frames.
--   * El partido Com vs Com si se juega solo y ya se volcó: 56 wavs, 42 sin
--     NINGUN sonido y 14 trozos que son 3 efectos distintos (spc_segmenta,
--     umbral 0,03).  O sea, DURANTE EL JUEGO NO HAY MUSICA DE FONDO, solo
--     efectos de 1,4 a 2,9 segundos.
--   * SI suena en los menus: ENVX con 5-6 voces a la vez en GAME SELECT
--     (frame 1300: 127,10,127,123,122,127) y en PLAYER/COURT SELECT, y en la
--     cortinilla de entrada (frames 2599-2901).
--
-- Ese es el hueco que llena este script: los .spc de los menus y de la
-- cortinilla, que hasta ahora solo habian salido en vivo y no se habian
-- vuelcado (las corridas de spc_partido empezaban a volcar en el frame 2900,
-- cuando los menus ya habian pasado).
--
-- COMO NAVEGA SIN CONTAR PANTALLAS
-- ================================
-- Con la misma regla ya medida por tamano de PNG (no por suponer cuantas
-- pantallas hay):
--
--   >= 20000 bytes  es un menu y se aprieta start
--   3000..19999     es pantalla de juego y se PARA
--   <= 3000         es negro de transicion y se espera
--
-- Lo que cambia aqui es que entre pulsacion y pulsacion pasan 350 frames,
-- que es lo que hace falta para DEMORARSE en cada menu y poder volcarlo
-- mientras suena: con la adaptativa de spc_comvscom (150 frames) los menus se
-- pasaban de largo y solo se volcaba el partido.
--
-- Tamaños medidos (spc_navega, spc_partido, spc_comvscom):
--   10706 titulo | 22695 GAME SELECT | 23415/23417 PLAYER SELECT
--   23874 COURT SELECT | 21323 SET SELECT | 4127 cortinilla de entrada
--
-- QUE DEJA
-- ========
--   menus/*.png         8 capturas para ver donde se estaba
--   menus/menus/*.spc   vuelcos: cadencia de 100 frames entre 1100 y 3400
--                       (los menus y la cortinilla) + ENVX a partir del 3400
--   menus/diario.txt    teclas, tamano de pantalla, vuelcos y ENVX
--
-- ARRANQUE (si Mesen2 GUI esta abierto, NO arranca en modo consola):
--   Mesen.exe --testrunner spc_menus.lua "smash.sfc" --timeout=400

local carpeta = emu.getScriptDataFolder()
local diario = carpeta .. "/diario.txt"
local ruta_spc = carpeta .. "/menus"

local TOTAL = 60
local MIN_SEPARACION = 30
local MAX_POR_ENVX = 36

-- Cadencia para MENUS y cortinilla (los menus suenan entre 1150 y ~3000)
local CADENCIA_DESDE, CADENCIA_HASTA, CADENCIA_PASO = 1100, 3400, 100
-- Despues, solo si suena (efectos de partido)
local ENVX_DESDE, ENVX_HASTA = 3400, 5200

local frames = 0
local hechos = 0
local ultimo_vuelco = -9999
local por_cadencia = 0
local por_envx = 0
local capturas = 0
local ultima_pulsacion = -9999

local function ap(s)
  local h = io.open(diario, "a")
  if h then
    h:write(s)
    h:write("\n")
    h:close()
  end
  print(s)
end

-- OJO: hay que leer emu.read(actual + i - 1).  Sin sumar i se lee siempre la
-- misma direccion y sale un bloque de bytes repetidos (asi se rompieron los
-- primeros 24 .spc, HALLAZGOS 11.2).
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

-- Cabecera .spc: 33 bytes de firma + 26/26/27 (sin ID666) + 30 y PC en 0x25.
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
  local h = io.open(string.format("%s/%03d_f%05d.png", carpeta, capturas, f), "wb")
  if h then
    h:write(png)
    h:close()
    ap(string.format("CAPTURA %02d frame=%d %d bytes (%s)", capturas, f, #png, motivo))
  end
end

-- Dos pulsaciones fijas para salir del titulo; el resto, adaptativo.
local pulsaciones = {
  { 700, 720, "titulo -> menu" },
  { 950, 970, "Exhibition" },
}

local ADAPTA_DESDE, ADAPTA_HASTA, ADAPTA_PASO = 1100, 4500, 100
local ESPERA_ENTRE_PULSACIONES = 350
local ADAPTA_TOPE = 10
local adaptas = 0
local adaptado = false
local ventana_adapta = nil

local capturar = { 1150, 1500, 1850, 2200, 2550, 2900, 3250, 3800 }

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
          "  motivo=adaptativo (menu)")
    end
    return
  end
  pcall(function() emu.setInput({}, 0) end)
end

emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)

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
  local desde_pulsar = frames - ultima_pulsacion

  if tam >= 20000 then
    if adaptas >= ADAPTA_TOPE then
      adaptado = true
      ventana_adapta = nil
      ap("adaptativo: tope de pulsaciones -> navegacion parada")
    elseif desde_pulsar >= ESPERA_ENTRE_PULSACIONES then
      adaptas = adaptas + 1
      ultima_pulsacion = frames
      ventana_adapta = { frames + 1, frames + 21 }
      ap(string.format("adaptativo frame=%d tam=%d (menu) -> aprieta (%d) y se demora",
        f, tam, adaptas))
    else
      ap(string.format("adaptativo frame=%d tam=%d (menu, aun no: %d/%d frames)",
        f, tam, desde_pulsar, ESPERA_ENTRE_PULSACIONES))
    end
  elseif tam >= 3000 then
    adaptado = true
    ventana_adapta = nil
    ap(string.format("adaptativo frame=%d tam=%d (pantalla de juego) -> se para", f, tam))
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

  if f >= CADENCIA_DESDE and f <= CADENCIA_HASTA
      and (f - CADENCIA_DESDE) % CADENCIA_PASO == 0
      and desde_ultimo >= MIN_SEPARACION and hechos < TOTAL then
    ultimo_vuelco = frames
    por_cadencia = por_cadencia + 1
    vuelco(envx, "menu")
  elseif f >= ENVX_DESDE and f <= ENVX_HASTA and sonando
      and por_envx < MAX_POR_ENVX
      and desde_ultimo >= MIN_SEPARACION and hechos < TOTAL then
    ultimo_vuelco = frames
    por_envx = por_envx + 1
    vuelco(envx, "efecto")
  end

  if frames == 5600 then
    ap("")
    ap(string.format(
      "RESUMEN: %d frames, %d fotos (%d de menus, %d de efectos), %d capturas, %d pulsaciones",
      f, hechos, por_cadencia, por_envx, capturas, adaptas))
  end
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
