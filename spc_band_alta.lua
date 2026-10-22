-- spc_band_alta.lua - CAPTURA EL INTRO ALTO DE UNA PISTA, PARA LA BANDA ALTA.
--
-- Hueco #5: banda_alta_<backdrop>.png solo existe para la noche (mundo
-- -42..-1, la valla/grada/publico que asoma SOLO cuando la camara sube,
-- dy>=+8).  El estadio tiene arte ahi (buf_5296, dy+40: valla teal + figura
-- de pie) pero no se extrajo: los frames del demo no bastan (uno solo a dy
-- alto, dx desconocido) y el barrido denso de la noche (m7probe) es de la
-- noche, no de la estadio.
--
-- POR QUE EL INTRO Y NO EL GAMEPLAY
-- ================================
-- spc_oficiales.lua monitorea a partir de F_PARTIDO+1500 (cuando ya se ha
-- ido el marcador de entrada) y FILTRA dy<=+6 (rango de seguimiento de
-- gameplay).  El barrido alto (dy hasta +40) ocurre en el INTRO, justo al
-- empezar el partido, y por eso queda fuera de esa captura.  Aqui se captura
-- EXACTAMENTE eso: la ventana de intro, dy>=+8, todo el dx que barra.
--
-- QUE HACE
-- ========
-- Igual que spc_oficiales (titulo, Exhibition, GAME SELECT con dos bajadas a
-- «Com vs Com», adaptativo hasta COURT SELECT, K bajadas, SET SELECT, partido),
-- pero al llegar al partido:
--
--   * MONITOREA desde F_PARTIDO (no +1500): la ventana de intro.
--   * Solo exige bgMode 1 (el render de partido; menus son mode 5/7).
--   * Guarda captura en CADA frame con dy>=+8 (el de la banda alta), sin el
--     filtro de seguimiento de gameplay (el intro se sale de el).  El dx,dy
--     sale de la MISMA ley calibrada: dx=128-hscroll, dy=128-vscroll.
--   * El nombre lleva dx,dy para poder coser despues por mundo
--     (mundo = pantalla - pan), igual que of_k<k>_*.png.
--
-- OJO con la rotacion del mode 7: en la transicion de entrada el mode 7
-- rota la escena y el scroll deja de ser paneo puro (la «zona del dip» de
-- m7probe).  Ese rango NO sirve para coser.  Se captura igual y el filtro
-- de costura (romtools/cose_banda_alta.py) valida la coherencia; si un frame
-- esta rotado, la valla saldria con costura y se descarta por voto.
--
-- QUE DEJA (K:\Documents\Mesen2\LuaScriptData\spc_band_alta\)
-- =========================================================
--   diario.txt                    una linea por evento y por captura
--   ba_k<k>_f<frame>_dx<dx>_dy<dy>.png   captura de intro alto con su pan
--   resumen_k<k>.txt              dy max visto, rangos, contadores
--
-- ARRANQUE (una pista por corrida):
--   Mesen.exe --testrunner spc_band_alta.lua "smash.sfc" --timeout=260
--
-- La costura en PNG la hace romtools/cose_banda_alta.py.

local carpeta = emu.getScriptDataFolder()
local diario = carpeta .. "/diario.txt"

local frames = 0
local K = 1                      -- la estadio (k1); #5 es de la estadio

-- el partido y la ventana de monitoreo (se fijan al ver COURT SELECT)
local F_PARTIDO, F_FIN = 0, 0
local MON_DESDE = 0
local adaptado = false
local resumido = false

local capturas = 0
local MAX_CAPTURAS = 500

-- lo visto (para el resumen)
local max_dy = -999
local min_dx, max_dx = 999, -999
local n_dy_alto = 0

local DY_ALTO = 8                -- a partir de aqui asoma la banda (-42..-1)

local function ap(s)
  local h = io.open(diario, "a")
  if h then
    h:write(s)
    h:write("\n")
    h:close()
  end
  print(s)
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
  local nombre = string.format("ba_k%d_f%05d_dx%+d_dy%+d.png", K, f, dx, dy)
  if guardar(nombre, png) then
    ap(string.format("CAPTURA k%d f=%d dx=%+d dy=%+d %d bytes (%s)",
      K, f, dx, dy, #png, motivo))
  else
    ap(string.format("CAPTURA k%d f=%d: NO SE HA PODIDO ESCRIBIR %s", K, f, nombre))
  end
end

------------------------------------------------------------------ navegacion
-- Igual que spc_oficiales: dos bajadas en GAME SELECT -> «Com vs Com», y el
-- adaptativo arranca en 1250.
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
    MON_DESDE = F_PARTIDO          -- INTRO: desde el arranque del partido
    -- la ventana de intro: ~3000 frames bastan para el barrido alto completo
    F_FIN = F_PARTIDO + 3000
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
        "RESUMEN k=%d: dy max=%+d  dx [%+d,%+d]  dy_alto(>=%d) frames=%d  capturas=%d",
        K, max_dy, min_dx, max_dx, DY_ALTO, n_dy_alto, capturas))
      guardar(string.format("resumen_k%d.txt", K), string.format(
        "k=%d\nmax_dy=%d\nmin_dx=%d\nmax_dx=%d\nn_dy_alto=%d\ncapturas=%d\n",
        K, max_dy, min_dx, max_dx, n_dy_alto, capturas))
    end
    return false
  end

  if MON_DESDE == 0 or frames < MON_DESDE then return false end

  local st = emu.getState()
  -- honestidad: solo el render de partido (bgMode 1).  Menus/titulos 5/7.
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

  if dy > max_dy then max_dy = dy end
  if dx < min_dx then min_dx = dx end
  if dx > max_dx then max_dx = dx end

  -- LA BANDA ALTA: solo asoma con dy>=+8.  Capturar todo ese regime, sin el
  -- filtro de gameplay (el intro se sale de el).  Cada 2 frames para no
  -- rellenar el disco de duplicados casi identicos (el voto por pixel no
  -- necesita todos).
  if dy >= DY_ALTO then
    n_dy_alto = n_dy_alto + 1
    if capturas < MAX_CAPTURAS and (frames % 2 == 0) then
      captura(dx, dy, "intro dy alto")
    end
  end

  return false
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)

ap("")
ap(string.format("=== spc_band_alta: pista k=%d (Com vs Com, intro alto) ===", K))
