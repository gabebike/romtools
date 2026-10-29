-- fisica.lua - ESTADO VIVO DEL PARTIDO, FRAME A FRAME.
--
-- Objetivo: sacar del emulador lo que hasta ahora se estimaba por imagen:
--   * FISICA: posicion/velocidad de la pelota y de los jugadores (RAM),
--   * SPRITES: OAM + CGRAM de cada frame (que objeto aparece y con que
--     paleta; el PNG va de contraste cada 30 frames),
--   * CAMARA: scroll real del PPU (Mode7 y las capas BG1/BG2/BG3).
--
-- Metodo (medido, no supuesto): la RAM de trabajo del juego es la WRAM
-- (131072 bytes) y sus variables viven en los primeros 8 KB: HALLAZGOS 6
-- ($0110/$0112 = X/Y de la pelota, $1D90.. staging) y HALLAZGOS 7
-- ($108E,Y / $1094,Y = estado de jugador).  Se vuelca $0000..$1FFF tal
-- cual, sin interpretar nada: la interpretacion se hace fuera, con
-- correlacion contra la OAM y el scroll.
--
-- SALIDA (carpeta de datos del script):
--   wram.bin   por frame: <u32 le frame><8192 bytes de $0000..$1FFF>
--   oam.bin    por frame: <u32 le frame><544 bytes>
--   cgram.bin  por frame: <u32 le frame><512 bytes>
--   ppu.txt    una linea por frame con el scroll de cada capa
--   f<NNNNN>.png  cada PNG_CADA frames (contraste)
--   diario.txt navegacion y progreso
--   listo.txt  al terminar
--
-- ARRANQUE:
--   Mesen.exe --testrunner fisica.lua "smash.sfc" --timeout=1200

local carpeta = emu.getScriptDataFolder()

local JUEGO_MAX = 1200     -- frames de partido que se vuelcan (20 s)
local PNG_CADA = 30
local LOG_CADA = 100

local frames = 0
local capturando = false
local terminado = false
local capturados = 0
local n_png, n_wram, n_oam, n_cgram = 0, 0, 0, 0
local tipo = {}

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

local function u32(f)
  return string.char(f % 256, math.floor(f / 256) % 256,
    math.floor(f / 65536) % 256, math.floor(f / 16777216) % 256)
end

---------------------------------------------------------------- 1) tipos
local function descubre_tipo(tam, nombre)
  for t = 0, 511 do
    local ok, n = pcall(emu.getMemorySize, t)
    if ok and type(n) == "number" and n == tam then
      return t
    end
  end
  return nil
end

local function descubrir()
  -- WRAM = 131072 bytes; OAM = 544; CGRAM = 512
  tipo.WRAM = descubre_tipo(131072, "WRAM")
  tipo.OAM = 18      -- medido en HALLAZGOS 12.2 (anim_jug lo revalida)
  tipo.CGRAM = 19
  local ok1, n1 = pcall(emu.getMemorySize, tipo.OAM)
  if not (ok1 and n1 == 544) then tipo.OAM = descubre_tipo(544, "OAM") end
  local ok2, n2 = pcall(emu.getMemorySize, tipo.CGRAM)
  if not (ok2 and n2 == 512) then tipo.CGRAM = descubre_tipo(512, "CGRAM") end
  local h = "# fisica.lua: tipos de memoria\n"
  h = h .. string.format("  WRAM  tipo=%s (esperado 131072)\n", tostring(tipo.WRAM))
  h = h .. string.format("  OAM   tipo=%s (esperado 544)\n", tostring(tipo.OAM))
  h = h .. string.format("  CGRAM tipo=%s (esperado 512)\n", tostring(tipo.CGRAM))
  escribir("cabecera.txt", h)
  ap(string.format("tipos: WRAM=%s OAM=%s CGRAM=%s",
    tostring(tipo.WRAM), tostring(tipo.OAM), tostring(tipo.CGRAM)))
  return tipo.WRAM ~= nil and tipo.OAM ~= nil and tipo.CGRAM ~= nil
end

---------------------------------------------------------------- 2) entradas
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

---------------------------------------------------------------- 3) scroll
local function scrolls()
  local s = emu.getState()
  local function num(clave)
    local v = s[clave]
    return tonumber(v) or -1
  end
  return string.format(
    "m7=%d,%d l0=%d,%d l1=%d,%d l2=%d,%d",
    num("ppu.mode7.hscroll"), num("ppu.mode7.vscroll"),
    num("ppu.layers[0].hscroll"), num("ppu.layers[0].vscroll"),
    num("ppu.layers[1].hscroll"), num("ppu.layers[1].vscroll"),
    num("ppu.layers[2].hscroll"), num("ppu.layers[2].vscroll"))
end

---------------------------------------------------------------- 4) frame
local function por_frame()
  if terminado then return false end
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0

  if frames == 1 then
    escribir("arrancado.txt", "fisica.lua cargada\n")
    if not descubrir() then
      terminado = true
      ap("SE PARA: no se encontraron los tipos de memoria (ver cabecera.txt)")
      return false
    end
    ap("FISICA: RAM+OAM+CGRAM+scroll por frame, partido Com vs Com")
    escribir("ppu.txt", "# frame | scroll de cada capa (valor -1 = no existe)\n")
  end

  adaptativo()

  if not capturando and adaptado then
    capturando = true
    ap("CAPTURA desde frame=" .. f)
  end

  if capturando then
    local w = lee(0, 8192, tipo.WRAM)
    if log_bin("wram.bin", u32(f) .. w) then n_wram = n_wram + 1 end

    local o = lee(0, 544, tipo.OAM)
    if log_bin("oam.bin", u32(f) .. o) then n_oam = n_oam + 1 end

    local c = lee(0, 512, tipo.CGRAM)
    if log_bin("cgram.bin", u32(f) .. c) then n_cgram = n_cgram + 1 end

    escribir("ppu.txt", string.format("F%d %s\n", f, scrolls()), "a")

    if capturados % PNG_CADA == 0 then
      local ok, png = pcall(function() return emu.takeScreenshot() end)
      if ok and type(png) == "string" and #png > 100
          and guardar(string.format("f%05d.png", frames), png) then
        n_png = n_png + 1
      end
    end

    capturados = capturados + 1
    if capturados % LOG_CADA == 0 then
      ap(string.format("F%05d emu=%d capturados=%d wram=%d oam=%d cgram=%d png=%d",
        frames, f, capturados, n_wram, n_oam, n_cgram, n_png))
    end

    if capturados >= JUEGO_MAX then
      terminado = true
      escribir("listo.txt", string.format(
        "fisica completa: %d frames (wram=%d oam=%d cgram=%d png=%d)\n",
        capturados, n_wram, n_oam, n_cgram, n_png))
      ap(string.format("LISTO: %d frames (wram=%d oam=%d cgram=%d png=%d)",
        capturados, n_wram, n_oam, n_cgram, n_png))
      return false
    end
  end
  return false
end

emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)
emu.addEventCallback(por_frame, emu.eventType.endFrame)
