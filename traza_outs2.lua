-- traza_outs2.lua - TRAZA DE MEDICION: tasa de outs del ROM (fase B).
--
-- FASE A (traza_outs.lua) no hallo el indice de llamada en WRAM: ni el
-- force-probe ni la correlacion con la banda de VRAM $D580 (que resulto ser
-- la cancha, redibujada cada frame, HALLAZGOS 21.4).  El xref Ghidra de la
-- tabla $00:F9B4 da 0 referencias (el texto se lee por bloques de datos
-- compilados).  Asi que se mide por donde SI se ve: la PANTALLA.
--
-- Lo que ya esta medido y se reutiliza tal cual (cosecha.lua v4):
--   * la banda de texto de llamada esta en las filas 179..204 del
--     framebuffer, color 0xE7E7E7 (blanco), y cuenta_blancos >= 6 la
--     detecta;
--   * hash_banda la identifica (se volca la banda solo si es una firma
--     nueva: son ~26 KB por llamada distinta).
--
-- Por frame (desde que el adaptativo detecta pantalla de juego):
--   * franja de WRAM $1000..$1440 (1088 B): pelota $141E..$1434 para
--     detectar botes (analiza_botes_rally.py) + posiciones de jugador;
--   * byte de flag: 1 = hay llamada activa en pantalla;
--   * en cada transicion off->on: frame + hash + n de blancos en llamas.log,
--     y la banda completa a llam_NNN.bin si el hash es nuevo.
-- El muestreo de pantalla es cada 2 frames (cosecha lo hacia asi: el
-- getScreenBuffer cuesta; una llamada dura decenas de frames, 2 frames de
-- precision bastan para emparejar con el bote).
--
-- ARRANQUE:
--   Mesen.exe --testrunner traza_outs2.lua "<rom>" --timeout=3600
--
-- SALIDA (carpeta de datos del script):
--   traza2.bin   por frame: <u32 le frame><1088 B WRAM $1000..$1440><u8 llamada>
--   llamas.log   transiciones: on frame=<n> hash=<h> blancos=<b> / off frame=<n>
--   llam_NNN.bin bandas ARGB (26 filas x 256 px) de firmas nuevas
--   diario.txt   navegacion y progreso
--   listo.txt    al terminar

local carpeta = emu.getScriptDataFolder()

local JUEGO_MAX = 100000    -- frames de partido que se vuelcan
local LOG_CADA = 5000
local SCREEN_CADA = 2       -- frames entre lecturas de pantalla

local frames = 0
local capturando = false
local terminado = false
local capturados = 0
local n_reg, n_llam = 0, 0
local llam_prev = false
local hashes = {}           -- hash -> nombre de fichero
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

-- bandas de pantalla medidas en cosecha.lua v4
local BANDA_L0, BANDA_L1 = 179, 204   -- filas del buffer de la llamada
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
  local h = "# traza_outs2.lua: tipos\n  WRAM tipo=" .. tostring(tipo.WRAM) .. "\n"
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
local function idx(x, y)
  return y * 256 + x + 1
end

-- conteo rapido de blancos con salida temprana (cosecha.lua v4)
local function cuenta_blancos(pantalla, y0, y1)
  local n = 0
  for y = y0, y1 do
    local base = y * 256
    for x = 0, 255 do
      if (pantalla[base + x + 1] & 0xFFFFFF) == BLANCO then
        n = n + 1
        if n >= 6 then
          return n
        end
      end
    end
  end
  return n
end

local function hash_banda(pantalla, y0, y1)
  local h = 0
  for y = y0, y1 do
    local base = y * 256
    for x = 0, 255 do
      local v = pantalla[base + x + 1] & 0xFFFFFF
      if v == BLANCO then
        h = (h * 31 + base + x + 1) % MOD
      end
    end
  end
  return h
end

-- volcado ARGB LE de la banda de llamada
local function volcar_banda(pantalla, nombre)
  local h = io.open(carpeta .. "/" .. nombre, "wb")
  if h == nil then
    return false
  end
  local t = {}
  local n = 0
  for y = BANDA_L0, BANDA_L1 do
    for x = 0, 255 do
      local v = pantalla[idx(x, y)] or 0
      n = n + 1
      t[n] = string.char(v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF, (v >> 24) & 0xFF)
      if n == 1024 then
        h:write(table.concat(t))
        t = {}
        n = 0
      end
    end
  end
  if n > 0 then
    h:write(table.concat(t))
  end
  h:close()
  return true
end

---------------------------------------------------------------- frame
local function por_frame()
  if terminado then return false end
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0

  if frames == 1 then
    escribir("arrancado.txt", "traza_outs2.lua cargada\n")
    if not descubrir() then
      terminado = true
      ap("SE PARA: WRAM no encontrada")
      return false
    end
    ap("TRAZA_OUTS2: botes (WRAM) + llamadas (banda 179..204 de pantalla)")
    escribir("llamas.log", "# transiciones de llamada (muestreo cada 2 frames)\n")
  end

  adaptativo()

  if not capturando and adaptado then
    capturando = true
    ap("CAPTURA desde frame=" .. f)
  end

  if capturando then
    -- ---- llamada en pantalla (cada 2 frames)
    local on = llam_prev
    if frames % SCREEN_CADA == 0 then
      local ok, pantalla = pcall(emu.getScreenBuffer)
      if ok and type(pantalla) == "table" and #pantalla >= 52480 then
        local blancos = cuenta_blancos(pantalla, BANDA_L0, BANDA_L1)
        on = blancos >= 6
        if on and not llam_prev then
          -- inicio de llamada: registrar firma y volcar si es nueva
          local h = hash_banda(pantalla, BANDA_L0, BANDA_L1)
          local nombre = hashes[h]
          if nombre == nil then
            n_llam = n_llam + 1
            nombre = string.format("llam_%03d.bin", n_llam)
            hashes[h] = nombre
            if not volcar_banda(pantalla, nombre) then
              ap("ERR volcando banda " .. nombre)
            end
          end
          escribir("llamas.log",
            string.format("on  frame=%d hash=%d blancos=%d archivo=%s\n",
              frames, h, blancos, nombre), "a")
          ap(string.format("LLAMADA frame=%d hash=%d -> %s", frames, h, nombre))
        elseif not on and llam_prev then
          escribir("llamas.log", string.format("off frame=%d\n", frames), "a")
        end
        llam_prev = on
      end
    end

    -- ---- WRAM (pelota + jugadores) cada frame
    local b = lee(0x1000, 1088, tipo.WRAM)
    local flag = on and 1 or 0
    if log_bin("traza2.bin", u32(f) .. b .. string.char(flag)) then
      n_reg = n_reg + 1
    end

    capturados = capturados + 1
    if capturados % LOG_CADA == 0 then
      ap(string.format("F%06d emu=%d registros=%d llamadas=%d",
        frames, f, n_reg, n_llam))
    end

    if capturados >= JUEGO_MAX then
      terminado = true
      escribir("listo.txt", string.format(
        "traza completa: %d frames (registros=%d, llamadas distintas=%d)\n",
        capturados, n_reg, n_llam))
      ap(string.format("LISTO: %d frames (registros=%d, llamadas distintas=%d)",
        capturados, n_reg, n_llam))
      return false
    end
  end
  return false
end

emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)
emu.addEventCallback(por_frame, emu.eventType.endFrame)
