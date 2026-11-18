-- spc_oficiales.lua - RAFAGA DE JUEGO DE UNA PISTA, PARA EXTRAER LOS OFICIALES.
--
-- POR QUE EXISTE ESTE SCRIPT
-- =========================
-- Hueco #6: juez_<pista>.png y juez_izq_<pista>.png solo existen para la noche
-- y el estadio; las otras siete pistas se quedan con figura_der/figura_izq (los
-- muñecos residuales de 5x53 y 7x27).  Para extraerlos hacen falta frames en
-- los que la camara este paneada, y LOS FRAMES EXISTENTES NO SIRVEN: los cuatro
-- k<k>_0N de spc_pistas estan todos a paneo 0, medido hoy en los ppu_k<k>.txt
-- (hscroll=vscroll=128 en el frame exacto del k<k>_03, y la ley pan=128-reg de
-- arranque.lua da dx=dy=0).  El partido de spc_pistas ademas esta PARADO
-- (1P vs Com no arranca, HALLAZGOS 11.9), asi que la camara ni se mueve.
--
-- LA PISTA SI SE MUEVE EN Com vs Com (medido, no supuesto): spc_comvscom.lua
-- llega al partido a las 2149 y los ENVX del SPC siguen vivos pasados los
-- 50000 frames (golpes a lo largo deTODO el rato), o sea que la CPU juega sola.
--
-- QUE HACE
-- ========
-- Navega igual que spc_pistas (titulo, Exhibition, adaptativo por tamanos de
-- PNG hasta COURT SELECT, k bajadas, SET SELECT, partido), con DOS CAMBIOS:
--
--   * En GAME SELECT pulsa DOWN dos veces (frames 1150 y 1180, medidos en
--     spc_comvscom: dejan el cursor en «Com vs Com») y el adaptativo arranca
--     en 1250 en vez de 1100.  Asi el partido se juega solo.
--   * NO vuelca VRAM/CGRAM/OAM (eso lo hace lento e innecesario aqui).  En su
--     lugar, pasado F_PARTIDO+1500 (el marcador grande ya se ha ido: k0_02 en
--     F_PARTIDO+600 lo trae, k0_03 en +1000 ya no), lee CADA frame el scroll
--     del BG1 y guarda captura en los EXTREMOS de paneo:
--
--         dx = 128 - hscroll     dy = 128 - vscroll
--
--     La ley esta calibrada dos veces: por registro (arranque.lua: hscroll 255
--     = dx -127 en la bajada, hscroll 68 = dx +60 en el espejo) y por las
--     parejas ya medidas por imagen (medir_panos.py -> panos.csv).  Y el
--     ancla de la calibracion de estas pistas: ppu_k<k>.txt (128/128) contra
--     k<k>_03, que es paneo 0 por imagen (las dos figuras asomando por los
--     bordes tal cual deja la geometria a dx=0).
--
--     Guarda: (a) capturas que baten records de dx (para el juez de la silla,
--     que empieza a verse entero con dx<=-10) y de dx positivo (para el
--     texturon izquierdo, que necesita dx>=+13 y quiere +28, el tope medido en
--     gameplay); (b) capturas periodicas mientras la camara se sostiene en el
--     extremo, para que el voto tenga n>=3 celdas y pueda limpiar jugadores,
--     pelota y marcador.
--
--     Filtro de honestidad: SOLO guarda con dx en [-30,+35] y dy en [-40,+6],
--     que es el rango de SEGUIMIENTO medido (-23..+28, -31..+2).  Lo que se
--     sale es la transicion de entrada (el mode 7 rota la escena ahi y el
--     scroll deja de ser paneo puro; medido en m7probe: la zona del dip).
--
-- QUE DEJA (R:\Documents\Mesen2\LuaScriptData\spc_oficiales\)
-- ===========================================================
--   pista.txt                    entrada: numero de pista (0..8)
--   diario.txt                   una linea por evento y por captura
--   of_k<k>_f<frame>_dx<dx>_dy<dy>.png   captura con su paneo en el nombre
--   resumen_k<k>.txt             min/max de dx,dy y contadores
--
-- ARRANQUE (una pista por corrida, como spc_pistas):
--   Mesen.exe --testrunner spc_oficiales.lua "smash.sfc" --timeout=520
--
-- La extraccion de los PNG la hace romtools/exporta_jueces_pistas.py.

local carpeta = emu.getScriptDataFolder()
local diario = carpeta .. "/diario.txt"

local frames = 0
local K = 0

-- el partido y la ventana de monitoreo (se fijan al ver COURT SELECT)
local F_PARTIDO, F_FIN = 0, 0
local MON_DESDE = 0
local resumido = false

local capturas = 0
local MAX_CAPTURAS = 150

-- extremos VISTOS y GUARDADOS
local min_dx, max_dx = 999, -999
local min_dy, max_dy = 999, -999
local g_min_dx, g_max_dx = 999, -999
local ult_der, ult_izq = -9999, -9999

-- el rango honesto de seguimiento de la camara (medido en gameplay)
local DX_OK0, DX_OK1 = -30, 35
local DY_OK0, DY_OK1 = -40, 6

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

local function guardar(nombre, cuerpo)
  local h = io.open(carpeta .. "/" .. nombre, "wb")
  if h then
    h:write(cuerpo)
    h:close()
    return true
  end
  return false
end

local function captura(dx, dy, motivo)
  local f = tonumber(emu.getState()["frameCount"]) or 0
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" or #png < 100 then
    ap("CAPTURA FALLIDA frame " .. f .. ": " .. tostring(png))
    return
  end
  capturas = capturas + 1
  local nombre = string.format("of_k%d_f%05d_dx%+d_dy%+d.png", K, f, dx, dy)
  if guardar(nombre, png) then
    ap(string.format("CAPTURA k%d f=%d dx=%+d dy=%+d %d bytes (%s)",
      K, f, dx, dy, #png, motivo))
  else
    ap(string.format("CAPTURA k%d f=%d: NO SE HA PODIDO ESCRIBIR %s", K, f, nombre))
  end
end

------------------------------------------------------------------ navegacion
-- Igual que spc_pistas, con las dos bajadas de GAME SELECT medidas en
-- spc_comvscom (1150 y 1180 -> cursor en Com vs Com) y el adaptativo a 1250.
local pulsaciones = {
  { 700, 720, "titulo -> menu" },
  { 950, 970, "Exhibition" },
  { 1150, 1170, "GAME SELECT: bajar 1", "down" },
  { 1180, 1200, "GAME SELECT: bajar 2 -> Com vs Com", "down" },
}

local ADAPTA_DESDE, ADAPTA_HASTA, ADAPTA_PASO = 1250, 4000, 100
local ESPERA_ENTRE = 350
local COURT_MIN, COURT_MAX = 23600, 24200
local ADAPTA_TOPE = 8

local F_COURT = 0
local adaptado = false
local adaptas = 0
local ultima_pulsacion = -9999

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
    F_PARTIDO = frames + 650 + K * 70
    MON_DESDE = F_PARTIDO + 1500
    -- 18000 frames de partido = 5 min de juego: sobran para cientos de frames
    -- en cada extremo de paneo (en m7probe los dx>0 son ~10% del gameplay)
    F_FIN = F_PARTIDO + 18000
    for i = 0, K - 1 do
      local t = frames + 120 + i * 70
      pulsaciones[#pulsaciones + 1] = { t, t + 20, "elegir pista " .. K, "down" }
    end
    local tset = frames + 250 + K * 70
    local tpar = frames + 650 + K * 70
    pulsaciones[#pulsaciones + 1] = { tset - 1, tset + 20, "COURT -> SET" }
    pulsaciones[#pulsaciones + 1] = { tpar - 1, tpar + 20, "SET -> partido" }
    ap(string.format(
      "COURT SELECT en frame=%d tam=%d -> pista k=%d, abajo x%d, start en %d y %d",
      f, tam, K, K, tset, tpar))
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
  end
end

------------------------------------------------------------------ monitoreo
local function por_frame()
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0

  adaptativo()

  if F_FIN > 0 and frames >= F_FIN then
    if not resumido then
      resumido = true
      ap("")
      ap(string.format(
        "RESUMEN k=%d: dx visto [%+d,%+d] dy visto [%+d,%+d] " ..
        "dx guardado [%+d,%+d] capturas=%d",
        K, min_dx, max_dx, min_dy, max_dy, g_min_dx, g_max_dx, capturas))
      guardar(string.format("resumen_k%d.txt", K), string.format(
        "k=%d\nvisto_dx_min=%d\nvisto_dx_max=%d\nvisto_dy_min=%d\nvisto_dy_max=%d\n" ..
        "guardado_dx_min=%d\nguardado_dx_max=%d\ncapturas=%d\n",
        K, min_dx, max_dx, min_dy, max_dy, g_min_dx, g_max_dx, capturas))
    end
    return false
  end

  -- solo en partido, pasado el marcador de entrada
  if MON_DESDE == 0 or frames < MON_DESDE then return false end

  local st = emu.getState()
  -- honestidad: solo el partido (bgMode 1, medido en ppu_k*.txt).  Los menus
  -- y titulos (mode 5/7) traen scrolls que pasarian el filtro de rango.
  if tonumber(st["ppu.bgMode"]) ~= 1 then return false end
  local hs = tonumber(st["ppu.mode7.hscroll"])
  local vs = tonumber(st["ppu.mode7.vscroll"])
  if hs == nil or vs == nil then
    hs = tonumber(st["ppu.layers[0].hscroll"])
    vs = tonumber(st["ppu.layers[0].vscroll"])
  end
  if hs == nil or vs == nil then return false end
  local dx = 128 - hs
  local dy = 128 - vs

  -- honestidad: fuera del rango de seguimiento medido no es paneo puro
  if dx < DX_OK0 or dx > DX_OK1 or dy < DY_OK0 or dy > DY_OK1 then return false end

  if dx < min_dx then min_dx = dx end
  if dx > max_dx then max_dx = dx end
  if dy < min_dy then min_dy = dy end
  if dy > max_dy then max_dy = dy end

  if capturas >= MAX_CAPTURAS then return false end

  -- EL JUEZ DE LA SILLA: mundo x251..265 entero en pantalla con dx<=-10
  if dx <= -10 and (frames - ult_der) >= 3 then
    local nuevo = dx < g_min_dx
    local suelto = (dx <= -14 and (frames - ult_der) >= 30)
    if nuevo or suelto then
      if nuevo then g_min_dx = dx end
      ult_der = frames
      captura(dx, dy, nuevo and "record dx negativo" or "sostenido dx negativo")
    end
  end

  -- EL TEXTURON IZQUIERDO: el oficial (mundo -13..+7) con dx>=+13, y el
  -- margen hasta mundo -28 con dx=+28 (el tope de seguimiento medido)
  if dx >= 13 and (frames - ult_izq) >= 3 then
    local nuevo = dx > g_max_dx
    local suelto = (dx >= 24 and (frames - ult_izq) >= 25) or
                   (dx >= 18 and (frames - ult_izq) >= 75)
    if nuevo or suelto then
      if nuevo then g_max_dx = dx end
      ult_izq = frames
      captura(dx, dy, nuevo and "record dx positivo" or "sostenido dx positivo")
    end
  end

  return false
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)

K = leer_pista()
ap("")
ap(string.format("=== spc_oficiales: pista k=%d (Com vs Com) ===", K))
