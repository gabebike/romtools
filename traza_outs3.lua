-- traza_outs3.lua - VERA EL BOTE: pantalla en cada rebote + texto en toda la
-- pantalla (para cazar la llamada del arbitro).
--
-- POR QUE EXISTE
-- =============
-- traza_outs2 detecto 962 botes y 3 mensajes en la banda inferior (FINAL SET,
-- BREAK POINT, MATCH POINT), pero NINGUNA llamada de linea: o no se muestra
-- ahi, o de otro color, o el demo CPU vs CPU no produce outs.  Las coordenadas
-- WRAM ($142B/$142C, $142F/$1430) tampoco dibujan una cancha reconocible, asi
-- que la clasificacion IN/OUT se hace EN PANTALLA: donde aterriza la pelota
-- contra las lineas de la pista, que se ven.
--
-- Lo que hace, por frame desde que el adaptativo detecta pantalla de juego:
--   * lee vz ($1426 s16) y z ($1433): al pasar de negativa a positiva con
--     z <= 1 hay BOTE (mismo criterio que analiza_traza_outs2.py);
--   * en el bote: guarda la franja WRAM $1000..$1440 y programa capturas en
--     el mismo frame y a +1, +3, +10, +25 frames (la llamada del arbitro
--     puede salir justo despues del rebote);
--   * cada 4 frames: hash de TODOS los pixels 0xE7E7E7 de la pantalla.  Ese
--     color es SOLO de texto (medido: ni la pista ni los jugadores lo usan),
--     asi que un hash nuevo = texto nuevo en cualquier sitio -> captura si la
--     firma no se ha visto antes.
--
-- ARRANQUE:
--   Mesen.exe --testrunner traza_outs3.lua "<rom>" --timeout=3600
--
-- SALIDA (carpeta de datos del script):
--   traza3.bin   por frame: <u32 le frame><1088 B WRAM $1000..$1440>
--   botes.log    por bote: frame vz_post z x_px y_px
--   b_<frame>.png       capturas en los frames del bote (f, f+1, f+3, f+10,
--                       f+25; el retraso se reconstruye desde botes.log)
--   textos.log   transiciones de texto: frame hash blancos archivo
--   t_<frame>.png       captura de un texto nuevo
--   diario.txt   navegacion y progreso
--   listo.txt    al terminar

local carpeta = emu.getScriptDataFolder()

local JUEGO_MAX = 100000    -- frames de partido que se vuelcan
local LOG_CADA = 5000
local TEXTO_CADA = 4        -- frames entre lecturas de pantalla
local RETRASOS = { 0, 1, 3, 10, 25 }

local frames = 0
local capturando = false
local terminado = false
local capturados = 0
local n_reg, n_bote, n_texto = 0, 0, 0
local vz_prev = 0
local pendientes = {}       -- frame -> true (capturas de bote programadas)
local hashes = {}           -- hash de texto -> nombre de fichero
local tipo = {}

-- Navegacion: titulo -> Exhibition -> Com vs Com (misma secuencia que
-- traza_paridad_rally.lua / fisica.lua, ya verificada).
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

local BLANCO = 0xE7E7E7
local MOD = 1099511627776              -- 2^40 (< 2^53: doble exacto)

local function escribir(nombre, texto, modo)
  local h = io.open(carpeta .. "/" .. nombre, modo or "w")
  if h then h:write(texto); h:close(); return true end
  return false
end

local function ap(s)
  escribir("diario.txt", s .. "\n", "a")
  print(s)
end

local function log_bin(nombre, cuerpo)
  local h = io.open(carpeta .. "/" .. nombre, "ab")
  if h then h:write(cuerpo); h:close(); return true end
  return false
end

local function lee(dir, n, t)
  local partes = {}
  local actual = dir
  local pendiente = n
  while pendiente > 0 do
    local trozo = math.min(pendiente, 256)
    local args = {}
    for i = 1, trozo do
      args[i] = emu.read(actual + i - 1, t)
    end
    partes[#partes + 1] = string.char(table.unpack(args))
    actual = actual + trozo
    pendiente = pendiente - trozo
  end
  return table.concat(partes)
end

local function u32(f)
  return string.char(f % 256, math.floor(f / 256) % 256,
    math.floor(f / 65536) % 256, math.floor(f / 16777216) % 256)
end

local function u16(v)
  return string.char(v % 256, math.floor(v / 256) % 256)
end

local function s16(lo, hi)
  local v = lo + hi * 256
  if v >= 0x8000 then return v - 0x10000 end
  return v
end

local function descubre_tipo(tam)
  for t = 0, 511 do
    local ok, n = pcall(emu.getMemorySize, t)
    if ok and type(n) == "number" and n == tam then
      return t
    end
  end
  return nil
end

local function descubrir()
  tipo.WRAM = descubre_tipo(131072)
  local h = "# traza_outs3.lua: tipos\n  WRAM tipo=" .. tostring(tipo.WRAM) .. "\n"
  escribir("cabecera.txt", h)
  ap("tipos: WRAM=" .. tostring(tipo.WRAM))
  return tipo.WRAM ~= nil
end

---------------------------------------------------------------- entradas
local function en_encuesta()
  for _, p in ipairs(pulsaciones) do
    if frames >= p[1] and frames <= p[2] then
      pcall(function() emu.setInput({ [p[3]] = true }, 0) end)
      if frames == p[1] then
        ap("PULSA " .. p[3] .. " frame=" .. (tonumber(emu.getState()["frameCount"]) or 0)
          .. " motivo=" .. p[4])
      end
      return
    end
  end
  if ventana_adapta and frames >= ventana_adapta[1] and frames <= ventana_adapta[2] then
    pcall(function() emu.setInput({ ["start"] = true }, 0) end)
    return
  end
  pcall(function() emu.setInput({}, 0) end)
end

local function adaptativo()
  if adaptado or capturando or frames < ADAPTA_DESDE or frames > ADAPTA_HASTA then return end
  if (frames - ADAPTA_DESDE) % ADAPTA_PASO ~= 0 then return end
  local f = tonumber(emu.getState()["frameCount"]) or 0
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" then
    ap("adaptativo: captura fallida frame=" .. f .. ": " .. tostring(png))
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
    ap(string.format("adaptativo frame=%d tam=%d (pantalla de juego) -> CAPTURA", f, tam))
  else
    ap(string.format("adaptativo frame=%d tam=%d (negro) -> se espera", f, tam))
  end
end

---------------------------------------------------------------- pantalla
-- hash de TODOS los pixels blancos de texto: posicion dentro del buffer
local function hash_texto(pantalla)
  local h = 0
  for i = 1, 56448 do
    local v = pantalla[i]
    if v ~= nil and (v & 0xFFFFFF) == BLANCO then
      h = (h * 31 + i) % MOD
    end
  end
  return h
end

local function cuenta_blancos(pantalla)
  local n = 0
  for i = 1, 56448 do
    local v = pantalla[i]
    if v ~= nil and (v & 0xFFFFFF) == BLANCO then
      n = n + 1
    end
  end
  return n
end

local function guardar_png(nombre, png)
  local h = io.open(carpeta .. "/" .. nombre, "wb")
  if h == nil then return false end
  h:write(png)
  h:close()
  return true
end

---------------------------------------------------------------- frame
local function por_frame()
  if terminado then return false end
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0

  if frames == 1 then
    escribir("arrancado.txt", "traza_outs3.lua cargada\n")
    if not descubrir() then
      terminado = true
      ap("SE PARA: WRAM no encontrada")
      return false
    end
    ap("TRAZA_OUTS3: capturas en cada bote + texto E7 en toda la pantalla")
    escribir("botes.log", "# frame vz_post z x_px y_px\n")
    escribir("textos.log", "# transiciones de texto (E7E7E7 en cualquier fila)\n")
  end

  adaptativo()

  if not capturando and adaptado then
    capturando = true
    ap("CAPTURA desde frame=" .. f)
  end

  if not capturando then
    return false
  end

  -- ---- bote: vz de negativa a positiva con z <= 1
  --
  -- OJO AL ORDEN: primero se detecta el bote y DESPUES se vuelcan las
  -- capturas pendientes.  Al reves, el retraso 0 se programaria despues de
  -- comprobarse y la captura del propio frame del bote se perderia.
  local vz = s16(emu.read(0x1426, tipo.WRAM), emu.read(0x1427, tipo.WRAM))
  local z = emu.read(0x1433, tipo.WRAM)
  if vz_prev < 0 and vz >= 0 and z <= 1 then
    n_bote = n_bote + 1
    local x = emu.read(0x142B, tipo.WRAM) + emu.read(0x142C, tipo.WRAM) * 256
    local y = emu.read(0x142F, tipo.WRAM) + emu.read(0x1430, tipo.WRAM) * 256
    escribir("botes.log", string.format("%d %d %d %d %d\n", f, vz, z, x, y), "a")
    log_bin("traza3.bin", u32(f) .. lee(0x1000, 1088, tipo.WRAM))
    n_reg = n_reg + 1
    for _, d in ipairs(RETRASOS) do
      pendientes[f + d] = true
    end
    if n_bote % 50 == 0 then
      ap(string.format("BOTE #%d frame=%d vz=%d z=%d", n_bote, f, vz, z))
    end
  end
  vz_prev = vz

  -- ---- capturas de bote programadas
  if pendientes[f] then
    pendientes[f] = nil
    local ok, png = pcall(function() return emu.takeScreenshot() end)
    if ok and type(png) == "string" and #png > 500 then
      guardar_png(string.format("b_%06d.png", f), png)
    else
      ap("ERR captura de bote frame=" .. f .. ": " .. tostring(png))
    end
  end

  -- ---- texto nuevo en cualquier sitio (cada TEXTO_CADA frames)
  if frames % TEXTO_CADA == 0 then
    local ok, pantalla = pcall(emu.getScreenBuffer)
    if ok and type(pantalla) == "table" and #pantalla >= 52480 then
      local h = hash_texto(pantalla)
      if hashes[h] == nil and n_texto < 2000 then
        local blancos = cuenta_blancos(pantalla)
        n_texto = n_texto + 1
        local nombre = string.format("t_%06d.png", f)
        hashes[h] = nombre
        local okp, png = pcall(function() return emu.takeScreenshot() end)
        if okp and type(png) == "string" and #png > 500 then
          guardar_png(nombre, png)
        end
        escribir("textos.log",
          string.format("frame=%d hash=%d blancos=%d archivo=%s\n",
            f, h, blancos, nombre), "a")
        if blancos >= 6 then
          ap(string.format("TEXTO frame=%d hash=%d blancos=%d -> %s", f, h, blancos, nombre))
        end
      end
    end
  end

  capturados = capturados + 1
  if capturados % LOG_CADA == 0 then
    ap(string.format("F%06d emu=%d botes=%d textos=%d",
      frames, f, n_bote, n_texto))
  end

  if capturados >= JUEGO_MAX then
    terminado = true
    escribir("listo.txt", string.format(
      "traza completa: %d frames (botes=%d, textos distintos=%d)\n",
      capturados, n_bote, n_texto))
    ap(string.format("LISTO: %d frames (botes=%d, textos distintos=%d)",
      capturados, n_bote, n_texto))
    return false
  end
  return false
end

emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)
emu.addEventCallback(por_frame, emu.eventType.endFrame)
