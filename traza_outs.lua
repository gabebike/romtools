-- traza_outs.lua - TRAZA PARA MEDIR LA TASA DE OUTS DEL ROM (fase A).
--
-- POR QUE EXISTE
-- ==============
-- Falta medir la tasa de outs laterales del original para poder calibrar la
-- dispersion (sigma) de nuestro clon contra el ROM.  La pelota ya se traza
-- (analiza_botes_rally.py detecta botes por vz en $1426), pero la CLASIFICACION
-- IN/OUT la decide el arbitro con su propia llamada (tabla $00:F9B4, HALLAZGOS
-- seccion 2): 4-7 = IN, 8-9 = OUT, 11-14 = WALL, 17-20 = GORO.  Si se tiene la
-- llamada activa en el frame del bote, la tasa sale directa del ROM, sin
-- convertir pixeles a metros.
--
-- FASE A: DESCUBRIR LA VARIABLE WRAM DEL INDICE DE LLAMADA
-- ========================================================
-- El force-probe (fuerza_llam_diff.py) solo vio el banner FINAL SET y no hallo
-- el indice.  Aqui se tira una traza larga con:
--   * la banda de texto de llamada (VRAM mapa 0xD000 filas 22-24 = 0xD580..,
--     192 bytes, igual que cosecha_llam.py) VOLCADA SOLO AL CAMBIAR, y
--   * dos franjas de WRAM TODOS los frames, para correlacionar despues:
--       A = $0000..$01FF  (512 B: $0021, $0055..$0058, $00CE, ...)
--       B = $1000..$1440  (1088 B: candidatos $104C..$1376 + pelota
--                          $141E..$1434 + posiciones de jugador $102A..)
-- El que cambie en los frames de cambio de banda con valores 0..26 es el
-- indice.  Se correlaciona fuera, en Python; aqui no se interpreta nada.
--
-- Ademas se vuelcan UNA VEZ la VRAM completa y la CGRAM, para poder renderizar
-- la banda (render_llam_texto.py) y leer a mano que decia cada llamada.
-- El scroll del modo 7 va en diario: si hiciera falta convertir px a metros,
-- ahi esta el paneo.
--
-- ARRANQUE:
--   Mesen.exe --testrunner traza_outs.lua "<rom>" --timeout=1800
--
-- SALIDA (carpeta de datos del script):
--   traza.bin   por frame: <u32 le frame><512 A><1088 B><u16 nb><nb banda>
--   vram0.bin   VRAM completa (65536) al empezar a capturar
--   cgram0.bin  CGRAM (512) al empezar a capturar
--   diario.txt  navegacion, progreso y scroll (m7= h,v)
--   listo.txt   al terminar

local carpeta = emu.getScriptDataFolder()

local JUEGO_MAX = 10000     -- frames de partido que se vuelcan
local LOG_CADA = 1000

local frames = 0
local capturando = false
local terminado = false
local capturados = 0
local n_reg, n_banda = 0, 0
local banda_prev = nil
local tipo = {}

-- Navegacion: titulo -> Exhibition -> Com vs Com (misma secuencia que
-- traza_paridad_rally.lua y fisica.lua, ya verificada en esas corridas).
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

local function escribir(nombre, texto, modo)
  local h = io.open(carpeta .. "/" .. nombre, modo or "w")
  if h then h:write(texto); h:close(); return true end
  return false
end

local function ap(s)
  escribir("diario.txt", s .. "\n", "a")
  print(s)
end

local function guardar(nombre, cuerpo)
  local h = io.open(carpeta .. "/" .. nombre, "wb")
  if h then h:write(cuerpo); h:close(); return true end
  return false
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

local function u16(v)
  return string.char(v % 256, math.floor(v / 256) % 256)
end

local function u32(f)
  return string.char(f % 256, math.floor(f / 256) % 256,
    math.floor(f / 65536) % 256, math.floor(f / 16777216) % 256)
end

---------------------------------------------------------------- tipos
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
  tipo.VRAM = descubre_tipo(65536)
  tipo.CGRAM = descubre_tipo(512)
  local h = "# traza_outs.lua: tipos de memoria\n"
    .. string.format("  WRAM  tipo=%s (esperado 131072)\n", tostring(tipo.WRAM))
    .. string.format("  VRAM  tipo=%s (esperado 65536)\n", tostring(tipo.VRAM))
    .. string.format("  CGRAM tipo=%s (esperado 512)\n", tostring(tipo.CGRAM))
  escribir("cabecera.txt", h)
  ap(string.format("tipos: WRAM=%s VRAM=%s CGRAM=%s",
    tostring(tipo.WRAM), tostring(tipo.VRAM), tostring(tipo.CGRAM)))
  return tipo.WRAM ~= nil and tipo.VRAM ~= nil and tipo.CGRAM ~= nil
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

-- Deteccion del inicio del partido por tamano de captura (patron de
-- fisica.lua): menu = PNG grande, pantalla de juego = PNG pequeno.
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

---------------------------------------------------------------- scroll
local function scroll_m7()
  local s = emu.getState()
  local function num(clave)
    return tonumber(s[clave]) or -1
  end
  return string.format("m7=%d,%d",
    num("ppu.mode7.hscroll"), num("ppu.mode7.vscroll"))
end

---------------------------------------------------------------- frame
local function por_frame()
  if terminado then return false end
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0

  if frames == 1 then
    escribir("arrancado.txt", "traza_outs.lua cargada\n")
    if not descubrir() then
      terminado = true
      ap("SE PARA: no se encontraron los tipos de memoria (ver cabecera.txt)")
      return false
    end
    ap("TRAZA_OUTS: WRAM franjas + banda VRAM de llamada, partido Com vs Com")
  end

  adaptativo()

  if not capturando and adaptado then
    capturando = true
    -- VRAM y CGRAM completas UNA vez: para renderizar la banda despues.
    guardar("vram0.bin", lee(0, 65536, tipo.VRAM))
    guardar("cgram0.bin", lee(0, 512, tipo.CGRAM))
    escribir("ppu.txt", "# frame | scroll modo 7 (el paneo del ROM)\n")
    ap("CAPTURA desde frame=" .. f)
  end

  if capturando then
    local a = lee(0x0000, 512, tipo.WRAM)
    local b = lee(0x1000, 1088, tipo.WRAM)
    local banda = lee(0xD580, 192, tipo.VRAM)
    local nb = 0
    if banda ~= banda_prev then
      nb = 192
      banda_prev = banda
      n_banda = n_banda + 1
    end
    local reg = u32(f) .. a .. b .. u16(nb)
    if nb > 0 then reg = reg .. banda end
    if log_bin("traza.bin", reg) then n_reg = n_reg + 1 end

    escribir("ppu.txt", string.format("F%d %s\n", f, scroll_m7()), "a")

    capturados = capturados + 1
    if capturados % LOG_CADA == 0 then
      ap(string.format("F%05d emu=%d capturados=%d bandas=%d",
        frames, f, capturados, n_banda))
    end

    if capturados >= JUEGO_MAX then
      terminado = true
      escribir("listo.txt", string.format(
        "traza completa: %d frames (registros=%d, cambios de banda=%d)\n",
        capturados, n_reg, n_banda))
      ap(string.format("LISTO: %d frames (registros=%d, cambios de banda=%d)",
        capturados, n_reg, n_banda))
      return false
    end
  end
  return false
end

emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)
emu.addEventCallback(por_frame, emu.eventType.endFrame)
