-- spc_sirve.lua - EL PARTIDO ESPERA UN MANDO: BUSCAR EL MOMENTO EN QUE SUENA
--
-- POR QUE EXISTE ESTE SCRIPT
-- =========================
-- spc_partido.lua llego al partido (captura del frame 6599: la pista con los
-- cuatro jugadores) y mide dos cosas que no se esperaban:
--
--   1) ENVX = 0 en los 37 vuelcos desde el frame 3200 hasta el 10400, con el
--      PC del driver clavado en $087C-$0881 (bucle de reposo) y KON = $00.
--      O sea: SILENCIO TOTAL durante el partido entero.
--   2) Las capturas del frame 3299, 3999 y 5199 son IDENTICAS byte a byte
--      (MD5 FE54B590916A) y solo cambia la del 6599.  Una pantalla que no
--      cambia en 2000 frames y no suena es un juego ESPERANDO AL MANDO, no un
--      partido en marcha.
--
-- Asi que la hipotesis es que hace falta una pulsacion (saque, o empezar el
-- punto) y que la musica/los efectos empiezan ahi.  Este script no la
-- supone: manda botones de forma ciclica y MIDE ENVY en paralelo, y ademas
-- vuelca un .spc en cuanto ENVX deja de ser cero.  Asi el propio registro
-- dice en que frame empezo a sonar.
--
-- La navegacion hasta el partido es la misma que en spc_partido.lua, ya
-- medida (HALLAZGOS 11.4): start en 700, 950, 1200, 1500 y 1900, y despues
-- la adaptativa por tamano de PNG, que se para sola al ver una pantalla de
-- juego (3000..19999 bytes).
--
-- QUE DEJA
-- ========
--   sirve/*.png          capturas por la navegacion y el partido
--   sirve/sirve/*.spc    vuelcos, y sobre todo el primero con ENVX != 0
--   sirve/diario.txt     ENVX frame a frame + que boton se mando
--
-- ARRANQUE (si Mesen2 GUI esta abierto, NO arranca en modo consola):
--   Mesen.exe --testrunner spc_sirve.lua "smash.sfc" --timeout=600

local carpeta = emu.getScriptDataFolder()
local diario = carpeta .. "/diario.txt"
local ruta_spc = carpeta .. "/sirve"

local TOTAL = 30
local MIN_SEPARACION = 20

local frames = 0
local hechos = 0
local ultimo_vuelco = -9999
local capturas = 0
local botones_mandados = 0
local primer_sonido = nil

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

-- ------------------------------------------------------------------
-- Navegacion: ya medida.  Tamaños de PNG medidos (11.4 y las corridas de
-- spc_navega/spc_partido):
--   10706 titulo | 22695 GAME SELECT | 23415/23417 PLAYER SELECT
--   23874 COURT SELECT | 21323 SET SELECT | >=20000 = menu, se aprieta
--   3000..19999 = pantalla de juego, se para | <=3000 = negro, se espera
-- ------------------------------------------------------------------
local pulsaciones = {
  { 700, 720, "titulo -> menu" },
  { 950, 970, "Exhibition" },
  { 1200, 1220, "GAME SELECT: 1P vs Com" },
  { 1500, 1520, "PLAYER SELECT 1: MIKE" },
  { 1900, 1920, "PLAYER SELECT 2: confirmar" },
}

local ADAPTA_DESDE, ADAPTA_HASTA, ADAPTA_PASO = 2150, 6050, 150
local ADAPTA_TOPE = 10
local adaptas = 0
local adaptado = false
local ventana_adapta = nil

-- Desde que la navegacion se para, botones ciclicos cada 100 frames.
-- Se prueban los cuatro botones de cara: en la SNES el saque/golpe suele
-- estar en A o B, y X/Y suelen ser el golpe fuerte o el slice.
local PRUEBA_DESDE, PRUEBA_HASTA, PRUEBA_PASO = 2750, 6350, 100
local botones = { "a", "b", "x", "y" }
local en_prueba = false

local capturar = { 780, 1150, 1350, 1650, 2050, 2350, 2650, 3050, 3650, 4250, 4850, 5450, 6050, 6650 }

local function en_encuesta()
  -- 1) pulsaciones fijas de la navegacion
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
  -- 2) ventana adaptativa (solo mientras sea menu)
  if ventana_adapta and frames >= ventana_adapta[1] and frames <= ventana_adapta[2] then
    pcall(function() emu.setInput({ ["start"] = true }, 0) end)
    if frames == ventana_adapta[1] then
      ap("PULSA start  frame=" .. (tonumber(emu.getState()["frameCount"]) or 0) ..
          "  motivo=adaptativo (menu)")
    end
    return
  end
  -- 3) prueba de botones una vez ya en el partido
  if en_prueba and frames >= PRUEBA_DESDE and frames <= PRUEBA_HASTA then
    local i = math.floor((frames - PRUEBA_DESDE) / PRUEBA_PASO) % #botones + 1
    if (frames - PRUEBA_DESDE) % PRUEBA_PASO < 12 then
      local b = botones[i]
      pcall(function() emu.setInput({ [b] = true }, 0) end)
      if (frames - PRUEBA_DESDE) % PRUEBA_PASO == 0 then
        botones_mandados = botones_mandados + 1
        ap("PULSA " .. b .. "  frame=" .. (tonumber(emu.getState()["frameCount"]) or 0) ..
            "  (prueba " .. botones_mandados .. ")")
      end
      return
    end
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
    en_prueba = true
    ap(string.format(
      "adaptativo frame=%d tam=%d (pantalla de juego) -> se para la navegacion " ..
      "y se empieza a probar botones", f, tam))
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

  -- aviso de la primera vez que suena despues de la navegacion
  if en_prueba and sonando and primer_sonido == nil then
    primer_sonido = f
    ap(string.format(
      "PRIMER SONIDO frame=%d ENVX=%d,%d,%d,%d,%d,%d,%d,%d KON=$%02X (botones mandados: %d)",
      f, envx[0], envx[1], envx[2], envx[3], envx[4], envx[5], envx[6], envx[7],
      dsp(0x4C), botones_mandados))
  end

  local desde_ultimo = frames - ultimo_vuelco
  if f >= 2700 and sonando and desde_ultimo >= MIN_SEPARACION and hechos < TOTAL then
    ultimo_vuelco = frames
    vuelco(envx, primer_sonido == f and "sonido1" or "sonando")
  end

  -- ENVX cada 60 frames, para ver cuando empieza y cuando acaba
  if f >= 2700 and f <= 7000 and f % 60 == 0 and en_prueba then
    ap(string.format("ENVX frame=%d = %d,%d,%d,%d,%d,%d,%d,%d KON=$%02X PC=$%04X",
      f, envx[0], envx[1], envx[2], envx[3], envx[4], envx[5], envx[6], envx[7],
      dsp(0x4C), tonumber(emu.getState()["spc.pc"]) or 0))
  end

  if frames == 7400 then
    ap("")
    ap(string.format("RESUMEN: %d frames, %d fotos, %d capturas, %d botones, primer sonido=%s",
      f, hechos, capturas, botones_mandados, tostring(primer_sonido)))
  end
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
