-- spc_pistas.lua - VOLCAR LA VRAM Y LA CGRAM DE UNA PISTA ELEGIDA.
--
-- POR QUE EXISTE ESTE SCRIPT
-- =========================
-- Lo que falta por medir del ROM (R3: las nueve pistas, con publico) no
-- sale de las capturas: hace falta la VRAM tal cual la deja el juego y la
-- CGRAM con la que la pinta, y ademas el registro de cada capa del PPU
-- (direccion del tilemap, scroll, tamano del tile) que dice COMO se dibuja.
-- Eso solo lo da el emulador.
--
-- `volcado.lua` ya hacia el volcado, pero servia para una sola situacion
-- (el frame 400 de la partida de atraccion) y se tenia que cargar a mano en
-- Mesen2.  Este lo que cambia es que ANTES llega al partido: navega hasta
-- COURT SELECT, elige una de las nueve pistas contando pulsaciones de
-- abajo, entra y VUELCA.  El numero de pista no esta en el codigo: se lee de
-- un fichero `pista.txt`, para poder repetir la corrida NUEVE veces sin
-- tocar el script.
--
-- COMO SE SABE EN QUE PANTALLA SE ESTA (lo medido, no supuesto)
-- ============================================================
-- Regla ya medida con capturas en HALLAZGOS 11.8, con los tamanos de PNG
-- de esta version del ROM:
--
--   23716  titulo (Exhibition / Tournament / Option)
--   22695  GAME SELECT      «Choose combination»
--   23396..23417  PLAYER SELECT  «Choose character»  (NECESITA DOS START)
--   23874  COURT SELECT     «Select court», lista de nueve
--   21323  SET SELECT       «Choose how many sets»
--    5606  cortinilla de entrada
--    2915  partido (aqui se vuelca)
--
-- El tamano de COURT SELECT esta a 460 bytes del de PLAYER SELECT, que es
-- lo que separa la ventana de deteccion (23600..24200) de cualquier otro
-- menu.  Se exige ademas que ya se hayan dado al menos 3 pulsaciones
-- adaptativas, que solo pasan si antes estuvo GAME SELECT y las dos de
-- PLAYER SELECT.
--
-- SECUENCIA MEDIDA (spc_menus.lua, frames de su diario)
-- ====================================================
--   700  start  titulo -> menu
--   950  start  Exhibition -> GAME SELECT
--  1101  start  GAME SELECT -> PLAYER SELECT
--  1501  start  PLAYER SELECT (1)
--  1901  start  PLAYER SELECT (2) -> COURT SELECT
--  2399..2599    COURT SELECT visible
--  2701  start  COURT SELECT -> SET SELECT
--  3101  start  SET SELECT -> negro -> cortinilla -> partido
--
-- A partir de que se detecta COURT SELECT (frame F) el guion es fijo y con
-- margenes de sobra:
--
--   F+120+i*70   abajo, i = 0..k-1       (mover el raquetillo k veces)
--   F+250+k*70   start                    (COURT SELECT -> SET SELECT)
--   F+650+k*70   start                    (SET SELECT -> partido)
--   F+1650+k*70  dos series de VRAM (cada una, 65536 leidos en un frame)
--   F+1730+k*70  CGRAM y OAM
--   F+1900+k*70  fin
--
-- Por que +1650 y no +1450 como antes: la captura de control medido deja
-- ver que en F+1250 la pantalla aun es el MARCADOR (MIKE 0-0) y la cancha
-- solo aparece hacia F+1600 (k0_03_f03999).  El volcado viejo en F+1450
-- caia en mitad de la transicion marcador->cancha.
--
-- Por que DOS series de VRAM: para comprobar que coinciden, en vez de
-- fiarse de una.  Se leen ENTERAS en un solo frame cada una (medido hoy
-- con volcado17.lua: 4x65536 en un un callback cabe sobrado), asi la serie
-- es atomica y no puede mezclar estados si la pantalla cambia a mitad.
--
-- OJO CON EL TIPO DE MEMORIA (medido 2026-10-12): la VRAM del render es el
-- TIPO 17.  Los tipos 1 y 21 devuelven un buffer de alta entropia (4,4 %
-- de ceros, sin estructura de tiles) que NO es la VRAM; el 20 esta a ceros.
-- Las primeras nueve pistas se volcaron con el tipo 1 y salieron
-- inservibles.  El descubrimiento por tamano se queda con el primer tipo
-- de 65536 (el 1), por eso aqui se Fija a mano el 17 (CGRAM 19 y OAM 18
-- si coinciden con lo descubierto).
--
-- EL PARTIDO SE QUEDE PARADO Y BIEN
-- =================================
-- Medido en HALLAZGOS 11.9: el partido 1P vs Com no arranca (37
-- pulsaciones sin efecto, capturas identicas MD5 FE54B590916A).  Para
-- VOLCAR ESO ES UNA VENTAJA, no un problema: la cancha queda dibujada y
-- QUIETA, y lo que se vuelca es exactamente esa cancha.  No hace falta que
-- nadie saque.
--
-- QUE DEJA (K:\Documents\Mesen2\LuaScriptData\spc_pistas\)
-- =======================================================
--   pista.txt              entrada: el numero de pista elegida (0..8)
--   diario.txt             una linea por evento
--   eleccion_k0.png        captura de COURT SELECT tras elegir (el
--                          raquetillo dice que pista es esa)
--   partido_k0.png         captura del partido donde se volco
--   partido_k0_post.png    otra captura, para ver que seguia quieto
--   vram_k0_fNNNN.bin      65536 bytes, serie 1 (frame de inicio en el nombre)
--   vram_k0b_fNNNN.bin     65536 bytes, serie 2 (ha de coincidir con la 1)
--   cgram_k0.bin           512 bytes
--   oam_k0.bin             544 bytes
--   ppu_k0.txt             bgMode y las 4 capas: tilemap, scroll, tamano
--   cabecera.txt           tipos de memoria descubiertos (una sola vez)
--
-- ARRANQUE (si Mesen2 GUI esta abierto, NO arranca en modo consola):
--   Mesen.exe --testrunner spc_pistas.lua "smash.sfc" --timeout=300

local carpeta = emu.getScriptDataFolder()
local diario = carpeta .. "/diario.txt"

local frames = 0
local hechos = 0
local ultimo_vuelco = -9999
local capturas = 0
local series_vram = 0
local ultima_pulsacion = -9999
local adaptas = 0
local adaptado = false

-- numero de pista elegido por el usuario (0 = RESORT, 1 = LODGE, ...)
local K = 0

local function ap(s)
  local h = io.open(diario, "a")
  if h then
    h:write(s)
    h:write("\n")
    h:close()
  end
  print(s)
end

local function leer_pista()
  local h = io.open(carpeta .. "/pista.txt", "r")
  if not h then
    ap("AVISO: no hay pista.txt, se usa la 0 (RESORT)")
    return 0
  end
  local t = h:read("*a")
  h:close()
  local n = tonumber(t)
  if not n or n < 0 or n > 8 then
    ap("AVISO: pista.txt no trae un numero 0..8, se usa la 0")
    return 0
  end
  return math.floor(n)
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

local function guardar(nombre, cuerpo)
  local h = io.open(carpeta .. "/" .. nombre, "wb")
  if h then
    h:write(cuerpo)
    h:close()
    return true
  end
  return false
end

local function captura(motivo)
  local f = tonumber(emu.getState()["frameCount"]) or 0
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" or #png < 100 then
    ap("CAPTURA FALLIDA frame " .. f .. ": " .. tostring(png))
    return
  end
  capturas = capturas + 1
  local nombre = string.format("k%d_%02d_f%05d.png", K, capturas, f)
  if guardar(nombre, png) then
    ap(string.format("CAPTURA k%d frame=%d %d bytes (%s)", K, f, #png, motivo))
  else
    ap(string.format("CAPTURA k%d frame=%d: NO SE HA PODIDO ESCRIBIR %s", K, f, nombre))
  end
end

------------------------------------------------------------------ tipos
-- Los numeros NO estan en la documentacion disponible: se buscan midiendo
-- el tamano que devuelven, igual que volcado.lua (HALLAZGOS 8.9).
local ESPERA = { OAM = 544, CGRAM = 512, VRAM = 65536 }
local tipo = {}

local function descubrir()
  local por_tam = {}
  for t = 0, 511 do
    local ok, n = pcall(emu.getMemorySize, t)
    if ok and type(n) == "number" and n > 0 then
      if not por_tam[n] then por_tam[n] = {} end
      table.insert(por_tam[n], t)
    end
  end
  local h = "# spc_pistas.lua: tipos de memoria por su tamano\n"
  local hay = false
  for _, nombre in ipairs({ "OAM", "CGRAM", "VRAM" }) do
    local tam = ESPERA[nombre]
    local cands = por_tam[tam]
    if cands and #cands > 0 then
      tipo[nombre] = cands[1]
      hay = true
      h = h .. string.format("  %-6s tamano=%6d  tipo=%d\n", nombre, tam, cands[1])
    else
      h = h .. string.format("  %-6s tamano=%6d  NO ENCONTRADO entre 0..511\n",
        nombre, tam)
    end
  end
  -- Tipos MEDIDOS (volcado17 + cotejo de la pantalla de titulo al 100,000 %):
  --   VRAM del render = 17 (el descubrimiento por tamano elegia el 1, que
  --   es ruido inservible); CGRAM = 19; OAM = 18.
  local antes = string.format("vram=%d cgram=%d oam=%d",
    tipo.VRAM or -1, tipo.CGRAM or -1, tipo.OAM or -1)
  tipo.VRAM = 17
  tipo.CGRAM = 19
  tipo.OAM = 18
  h = h .. "  (por tamano: " .. antes .. ")\n"
  h = h .. "  (MEDIDO, se usa:    vram=17 cgram=19 oam=18)\n"
  guardar("cabecera.txt", h)
  return hay
end

------------------------------------------------------------------ PPU
local CLAVES_PPU = {
  "ppu.bgMode", "ppu.mainScreenLayers", "ppu.subScreenLayers",
  "ppu.directColorMode", "ppu.hiResMode", "ppu.overscanMode",
  "ppu.screenInterlace", "ppu.mode1Bg3Priority", "ppu.mosaicEnabled",
  "ppu.colorMathEnabled", "ppu.colorMathAddSubscreen",
  "ppu.colorMathSubtractMode", "ppu.colorMathHalveResult",
  "ppu.mode7.hscroll", "ppu.mode7.vscroll",
}

local function ppu_txt()
  local st = emu.getState()
  local lineas = { "# PPU de la pista k" .. K ..
    "  (frame " .. tostring(st["frameCount"]) .. ")" }
  for _, k in ipairs(CLAVES_PPU) do
    lineas[#lineas + 1] = string.format("  %-32s = %s", k, tostring(st[k]))
  end
  for l = 0, 3 do
    for _, campo in ipairs({ "tilemapAddress", "chrAddress", "hscroll", "vscroll",
                             "largeTiles", "doubleWidth", "doubleHeight" }) do
      local k = string.format("ppu.layers[%d].%s", l, campo)
      lineas[#lineas + 1] = string.format("  %-32s = %s", k, tostring(st[k]))
    end
  end
  return table.concat(lineas, "\n") .. "\n"
end

------------------------------------------------------------------ navegacion
-- Dos pulsaciones fijas midididas (spc_menus), y el resto adaptativo por
-- tamanos de PNG hasta encontrar COURT SELECT.
local pulsaciones = {
  { 700, 720, "titulo -> menu" },
  { 950, 970, "Exhibition" },
}

local ADAPTA_DESDE, ADAPTA_HASTA, ADAPTA_PASO = 1100, 4000, 100
local ESPERA_ENTRE = 350
local COURT_MIN, COURT_MAX = 23600, 24200
local ADAPTA_TOPE = 8

-- lo que se programa al encontrar COURT SELECT
local F_COURT = 0
local F_ABajo, F_SET, F_PARTIDO, F_VRAM, F_CGRAM, F_FIN = 0, 0, 0, 0, 0, 0

local function en_encuesta()
  for _, p in ipairs(pulsaciones) do
    if frames >= p[1] and frames <= p[2] then
      pcall(function() emu.setInput({ [p[4] or "start"] = true }, 0) end)
      if frames == p[1] then
        ap(string.format("PULSA %-5s frame=%d  motivo=%s",
          p[4] or "start", tonumber(emu.getState()["frameCount"]) or 0, p[3]))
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
  if not ok or type(png) ~= "string" then return end
  local tam = #png
  local desde = frames - ultima_pulsacion

  if tam >= COURT_MIN and tam <= COURT_MAX and adaptas >= 3 then
    adaptado = true
    F_COURT = frames
    F_ABajo = frames + 120
    F_SET = frames + 250 + K * 70
    F_PARTIDO = frames + 650 + K * 70
    F_VRAM = frames + 1650 + K * 70
    F_CGRAM = frames + 1730 + K * 70
    F_FIN = frames + 1900 + K * 70
    for i = 0, K - 1 do
      local t = F_ABajo + i * 70
      pulsaciones[#pulsaciones + 1] = { t, t + 20, "elegir pista " .. K, "down" }
    end
    pulsaciones[#pulsaciones + 1] = { F_SET - 1, F_SET + 20, "COURT -> SET" }
    pulsaciones[#pulsaciones + 1] = { F_PARTIDO - 1, F_PARTIDO + 20, "SET -> partido" }
    ap(string.format(
      "COURT SELECT en frame=%d tam=%d -> pista k=%d, abajo x%d, start en %d y %d",
      f, tam, K, K, F_SET, F_PARTIDO))
    captura("court select elegida")
  elseif tam >= 20000 then
    if adaptas >= ADAPTA_TOPE then
      adaptado = true
      ap("adaptativo: tope de pulsaciones, se para")
    elseif desde >= ESPERA_ENTRE then
      adaptas = adaptas + 1
      ultima_pulsacion = frames
      local t = frames + 1
      pulsaciones[#pulsaciones + 1] = { t, t + 20, "adaptativo (" .. adaptas .. ")" }
      ap(string.format("adaptativo frame=%d tam=%d (menu) -> aprieta (%d)",
        f, tam, adaptas))
    end
  elseif tam >= 3000 then
    ap(string.format("adaptativo frame=%d tam=%d (pantalla de juego) -> se para", f, tam))
  else
    ap(string.format("adaptativo frame=%d tam=%d (negro) -> se espera", f, tam))
  end
end

------------------------------------------------------------------ volcado
local function por_frame()
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0

  if frames == 1 then
    if not descubrir() then
      ap("SE PARA: no se han encontrado los tipos de memoria (mirar cabecera.txt)")
      return false
    end
  end

  adaptativo()

  -- captura del partido, antes y despues de volcar
  if F_PARTIDO > 0 and frames == F_PARTIDO + 600 then captura("partido, antes de volcar") end
  if F_PARTIDO > 0 and frames == F_FIN - 100 then captura("partido, despues de volcar") end

  ------------------------------------------------------------- VRAM
  -- Cada serie se lee ENTERA en un unico frame (atomico).  Primero se
  -- captura la pantalla, para poder comprobar despues QUE se volco.
  --
  -- CGRAM en el MISMO frame que la captura (medido 2026-10-13, k3): la
  -- paleta de la grada CICLA entre frames, y con la CGRAM de F+1730 (80
  -- frames despues) los colores de la grada capturada no estaban ni en la
  -- CGRAM.  Se vuelca tambien UN frame ANTES de la captura, para poder
  -- decidir despues con cual de los dos encaja la captura.
  if F_VRAM > 0 and frames == F_VRAM - 1 then
    guardar(string.format("cgram_k%d_f%04d.bin", K, frames),
      lee(0, ESPERA.CGRAM, tipo.CGRAM))
  end
  if F_VRAM > 0 and frames == F_VRAM then
    captura("pantalla en el instante del volcado")
    guardar(string.format("cgram_k%d_f%04d.bin", K, frames),
      lee(0, ESPERA.CGRAM, tipo.CGRAM))
    local v = lee(0, 65536, tipo.VRAM)
    if guardar(string.format("vram_k%d_f%04d.bin", K, frames), v) then
      series_vram = series_vram + 1
      ap(string.format("VRAM k%d serie=1 frame=%d (%d bytes)", K, frames, #v))
    end
    guardar("ppu_k" .. K .. ".txt", ppu_txt())
  elseif F_VRAM > 0 and frames == F_VRAM + 1 then
    local v = lee(0, 65536, tipo.VRAM)
    if guardar(string.format("vram_k%db_f%04d.bin", K, frames - 1), v) then
      series_vram = series_vram + 1
      ap(string.format("VRAM k%d serie=2 frame=%d (%d bytes)", K, frames, #v))
    end
  end

  ------------------------------------------------------------- CGRAM y OAM
  if F_CGRAM > 0 and frames == F_CGRAM then
    guardar("cgram_k" .. K .. ".bin", lee(0, ESPERA.CGRAM, tipo.CGRAM))
    guardar("oam_k" .. K .. ".bin", lee(0, ESPERA.OAM, tipo.OAM))
    ap(string.format("CGRAM+OAM k%d en frame=%d", K, f))
  end

  if frames == F_FIN then
    ap("")
    ap(string.format("RESUMEN k=%d: %d frames, %d series de VRAM, %d capturas",
      K, f, series_vram, capturas))
    return false
  end
  return false
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)

K = leer_pista()
ap("")
ap(string.format("=== spc_pistas: pista k=%d ===", K))
