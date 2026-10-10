-- spc_comvscom.lua - UN PARTIDO QUE SE SOLO, PARA ESCUCHAR LO QUE HAY EN JUEGO
--
-- POR QUE EXISTE ESTE SCRIPT
-- =========================
-- Dos corridas seguidas han llegado al partido (1P vs Com) y lo han encontrado
-- PARADO Y MUDO:
--
--   * spc_partido.lua: 37 vuelcos entre el frame 3200 y el 10400 con ENVX = 0,
--     PC del driver clavado en $087C-$0881 y KON = $00.  Y las capturas del
--     3299, 3999 y 5199 son IDENTICAS byte a byte (MD5 FE54B590916A).
--   * spc_sirve.lua: 37 pulsaciones de A, B, X y Y por si era el saque, y
--     siguió igual: de las 14 capturas, las de los frames 3650, 4850, 5450 y
--     6050 pesan 2815 bytes y las del 4250 y 6650, 2819.  Lo unico que sonó
--     fue la cortinilla de entrada (frames 2599-2901, 4-6 voces en ENVX).
--
-- Antes de seguir apretando botones a ciegas, la pregunta de fondo es si el
-- juego tiene musica DURANTE el punto, o solo en menus y cortinillas.  Para
-- eso no hace falta acertar ningun boton: en GAME SELECT la tercera opcion es
--  Com vs Com,  y ahi los dos lados los mueve la propia CPU.  Si con un punto
-- en marcha ENVX sigue a cero, es que en juego no hay musica; si se mueve,
-- sale el efecto (o la musica) sin depender de que yo acierte el saque.
--
-- Navegacion (medida en las corridas anteriores):
--   * start en 700 (titulo) y en 950 (Exhibition).
--   * GAME SELECT aparece en el 1149 y el cursor arranca en "1P vs Com": dos
--     1150 y 1180  DEJAN EL CURSOR EN "Com vs Com".  (Se comprueba en la
--     captura del 1350: hay que ver la raqueta en la tercera linea.)
--   * de 1250 en adelante, ADAPTATIVO: se aprieta start mientras la pantalla
--     pese >= 20000 (GAME SELECT 22695, PLAYER SELECT 23415/23417, COURT
--     SELECT 23874, SET SELECT 21323) y se PARA al ver 3000..19999, que es la
--     pantalla de juego.  Asi no hace falta contar cuantas pantallas hay.
--
-- QUE DEJA
-- ========
--   comvscom/*.png          14 capturas
--   comvscom/partido/*.spc  vuelcos por cadencia y por ENVX
--   comvscom/diario.txt     ENVX cada 120 frames + teclas + vuelcos
--
-- ARRANQUE (si Mesen2 GUI esta abierto, NO arranca en modo consola):
--   Mesen.exe --testrunner spc_comvscom.lua "smash.sfc" --timeout=640

local carpeta = emu.getScriptDataFolder()
local diario = carpeta .. "/diario.txt"
local ruta_spc = carpeta .. "/partido"

local TOTAL = 60
local MIN_SEPARACION = 30
local MAX_POR_ENVX = 27

local frames = 0
local hechos = 0
local ultimo_vuelco = -9999
local fijos = 0
local por_envx = 0
local capturas = 0
local primer_sonido_juego = nil

local function ap(s)
  local h = io.open(diario, "a")
  if h then
    h:write(s)
    h:write("\n")
    h:close()
  end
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

-- Pulsaciones fijas: [inicio, fin, boton, motivo]
local pulsaciones = {
  { 700, 720, "start", "titulo -> menu" },
  { 950, 970, "start", "Exhibition" },
  { 1150, 1165, "down", "GAME SELECT: bajar 1" },
  { 1180, 1195, "down", "GAME SELECT: bajar 2 -> Com vs Com" },
}

local ADAPTA_DESDE, ADAPTA_HASTA, ADAPTA_PASO = 1250, 7050, 150
local ADAPTA_TOPE = 12
local adaptas = 0
local adaptado = false
local ventana_adapta = nil

local capturar = { 780, 1100, 1350, 1650, 1950, 2250, 2550, 2900, 3400, 3900, 4500, 5200, 6000, 7000 }

local PRIMER_FIJO = 3200
local PASO_FIJO = 200
local ULTIMO_FIJO = 9800

local function en_encuesta()
  for _, p in ipairs(pulsaciones) do
    if frames >= p[1] and frames <= p[2] then
      pcall(function() emu.setInput({ [p[3]] = true }, 0) end)
      if frames == p[1] then
        ap("PULSA " .. p[3] .. "  frame=" .. (tonumber(emu.getState()["frameCount"]) or 0) ..
            "  motivo=" .. p[4])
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
  if tam >= 20000 and adaptas < ADAPTA_TOPE then
    adaptas = adaptas + 1
    ventana_adapta = { frames + 1, frames + 21 }
    ap(string.format("adaptativo frame=%d tam=%d (menu) -> aprieta (%d)", f, tam, adaptas))
  elseif tam >= 3000 then
    adaptado = true
    ventana_adapta = nil
    ap(string.format(
      "adaptativo frame=%d tam=%d (pantalla de juego) -> navegacion terminada", f, tam))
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

  -- primer sonido ya DENTRO del partido (navegacion terminada)
  if adaptado and sonando and primer_sonido_juego == nil then
    primer_sonido_juego = f
    ap(string.format(
      "PRIMER SONIDO EN JUEGO frame=%d ENVX=%d,%d,%d,%d,%d,%d,%d,%d KON=$%02X",
      f, envx[0], envx[1], envx[2], envx[3], envx[4], envx[5], envx[6], envx[7],
      dsp(0x4C)))
  end

  local desde_ultimo = frames - ultimo_vuelco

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

  -- ENVX cada 120 frames desde que la navegacion termina: es la linea de
  -- tiempo que dice si en el juego suena algo o no
  if adaptado and f % 120 == 0 then
    ap(string.format("ENVX frame=%d = %d,%d,%d,%d,%d,%d,%d,%d KON=$%02X",
      f, envx[0], envx[1], envx[2], envx[3], envx[4], envx[5], envx[6], envx[7],
      dsp(0x4C)))
  end

  if frames == 10200 then
    ap("")
    ap(string.format(
      "RESUMEN: %d frames, %d fotos (%d cadencia, %d envx), %d capturas, %d menus, primer sonido en juego=%s",
      f, hechos, fijos, por_envx, capturas, adaptas, tostring(primer_sonido_juego)))
  end
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
