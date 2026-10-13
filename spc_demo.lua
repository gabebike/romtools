-- spc_demo.lua - VOLCAR LA PISTA DEL PARTIDO DE ATTRACCION (la pista noche).
--
-- POR QUE EXISTE ESTE SCRIPT
-- =========================
-- El mapeo medido del COURT SELECT (capturas k*_01_f02399.png, todas
-- identicas, cursor en la primera entrada) dice que el menu de nueve
-- entradas es:
--
--   0 RESORT   1 LODGE   2 SHRINE   3 BEACH   4 MOUNTAIN
--   5 namco GRASS   6 namco HARD   7 namco CLAY   8 WHISTLE-STOP TOUR
--
-- O sea que solo hay OCHO pistas elegibles, y la pista AZUL de la
-- referencia (orig400: dentro (57,90,132), fuera (49,82,123)) NO es ninguna
-- de ellas.  Medido ademas comparando la CGRAM entera convertida a RGB
-- (mismo recipe (c<<3)|(c>>2): ninguno de los tres colores de la noche
-- aparece en NINGUNA de las nueve CGRAM de spc_pistas.  Y k8 volvio
-- identico a k4 (mismo md5), o sea que la novena entrada (WHISTLE-STOP
-- TOUR) no es una pista.
--
-- Esa pista solo aparece en el PARTIDO DE ATRACCION, que arranca SOLO desde
-- el encendido: medido en m7probe (t00405 ya es ese partido sin ninguna
-- pulsacion, y el demo dura hasta ~t02400).  El frame 400 ES el de la
-- referencia del proyecto.
--
-- POR QUE NO SE VUELCA EN UN FRAME FIJO
-- =====================================
-- El primer intento (frame fijo 400) trajo el LOGOTITULO (bgMode=7): el
-- arranque de una corrida de testrunner no coincide frame a frame con el de
-- m7probe.  Asi que se DETECTA el partido y se vuelveca cuando se dan las
-- condiciones medidas:
--
--   * ppu.bgMode == 1        (el partido; el logotitulo es el modo 7 y los
--                             menus grandes pesan 20000+ bytes de PNG)
--   * captura de 4000..9000  (el partido pesa eso en m7probe)
--   * BG1 vscroll == 128     (paneo 0: pan_y = 128 - vscroll, la posicion
--                             canonica de la referencia)
--
-- El demo es CPU vs CPU: el vscroll pasa por 128 muchas veces, y ademas el
-- partido pasa por fases (cortinilla, marcador entre puntos, juego).  Se
-- vuelca en los PRIMEROS momentos a paneo 0 (a partir de +120 frames de la
-- deteccion, para esquivar la cortinilla de entrada) y despues cada 400
-- frames, hasta 6 vuelcos: si el demo cambia de pista entre fases, cada
-- vuelco trae la que este en ese momento.  Cada vuelco va con su captura en
-- el MISMO frame.
--
-- INDICE k: se usan 0,1,2,4,5,6 (SE SALTA EL 3) porque pista_reconstruye.py
-- aplica la banda HDMA modelada solo cuando k==3 (era la de la pista k3
-- original); con otro dataset en la misma carpeta activaria la banda sin
-- motivo.
--
-- SALIDA (K:\Documents\Mesen2\LuaScriptData\spc_demo\)
-- ===================================================
--   diario.txt              una linea por evento
--   k<k>_01_fNNNN.png       captura en el instante del vuelco
--   cgram_k<k>_fNNNN.bin    512 bytes, CGRAM del frame del vuelco
--   cgramprev_k<k>_fNNNN.bin 512 bytes, del frame ANTERIOR (para medir el
--                           ciclo de paletas de la grada)
--   vram_k<k>_fNNNN.bin     65536 bytes, serie 1
--   vram_k<k>b_fNNNN.bin    65536 bytes, serie 2 (ha de coincidir con la 1)
--   ppu_k<k>.txt            bgMode, capas, scrolls, math
--   oam_k<k>.bin            544 bytes (informativo: el OAM leido no es
--                           valido para render, medido en spc_pistas)
--
-- Encaja con romtools/pista_reconstruye.py tal cual:
--   python pista_reconstruye.py K:\Documents\Mesen2\LuaScriptData\spc_demo <k>
--
-- ARRANQUE (si Mesen2 GUI esta abierto, NO arranca en modo consola):
--   Mesen.exe --testrunner spc_demo.lua "smash.sfc" --timeout=900

local carpeta = emu.getScriptDataFolder()
local diario = carpeta .. "/diario.txt"

local frames = 0
local en_partido = false
local f_partido = 0
local ultimo_vuelco = -10000
local vuelcos = 0
-- k indices: 0,1,2,4,5,6 (sin el 3; ver arriba)
local K_INDICES = { 0, 1, 2, 4, 5, 6 }
local FIN_TOPE = 12000
local serie2_pendiente = -1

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

local function leer_fichero(nombre)
  local h = io.open(carpeta .. "/" .. nombre, "rb")
  if not h then return nil end
  local c = h:read("*a")
  h:close()
  return c
end

-- hay que leer emu.read(actual + i - 1); sin sumar i se lee siempre la
-- misma direccion (HALLAZGOS 11.2)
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

local function captura_png()
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" then return nil end
  return png
end

local CLAVES_PPU = {
  "ppu.bgMode", "ppu.mainScreenLayers", "ppu.subScreenLayers",
  "ppu.directColorMode", "ppu.hiResMode", "ppu.overscanMode",
  "ppu.screenInterlace", "ppu.mode1Bg3Priority", "ppu.mosaicEnabled",
  "ppu.colorMathEnabled", "ppu.colorMathAddSubscreen",
  "ppu.colorMathSubtractMode", "ppu.colorMathHalveResult",
  "ppu.mode7.hscroll", "ppu.mode7.vscroll",
}

local function ppu_txt(k)
  local st = emu.getState()
  local lineas = { "# PPU de la pista del demo, vuelco k" .. k ..
    "  (frame " .. tostring(st["frameCount"]) .. ")" }
  for _, clave in ipairs(CLAVES_PPU) do
    lineas[#lineas + 1] = string.format("  %-32s = %s", clave, tostring(st[clave]))
  end
  for l = 0, 3 do
    for _, campo in ipairs({ "tilemapAddress", "chrAddress", "hscroll", "vscroll",
                             "largeTiles", "doubleWidth", "doubleHeight" }) do
      local clave = string.format("ppu.layers[%d].%s", l, campo)
      lineas[#lineas + 1] = string.format("  %-32s = %s", clave, tostring(st[clave]))
    end
  end
  return table.concat(lineas, "\n") .. "\n"
end

-- tipos MEDIDOS (volcado17 + cotejo de la pantalla de titulo al 100,000 %):
-- VRAM del render = 17 (el 1/21 es ruido y el 20 esta a ceros); CGRAM = 19;
-- OAM = 18.  El descubrimiento por tamano elegiria el 1, asi que se fija a
-- mano, igual que en spc_pistas.lua.
local TIPO_VRAM, TIPO_CGRAM, TIPO_OAM = 17, 19, 18

local function vuelco(k)
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0

  -- la CGRAM del frame ANTERIOR: el fichero cgramprev.bin se refresca en
  -- cada frame, asi que ahora mismo contiene el frame f-1
  local prev = leer_fichero("cgramprev.bin")
  if prev and #prev == 512 then
    guardar(string.format("cgramprev_k%d_f%04d.bin", k, f - 1), prev)
  end

  -- captura, CGRAM, PPU, OAM y VRAM: TODO en el mismo frame
  local png = captura_png()
  if png then
    guardar(string.format("k%d_01_f%05d.png", k, f), png)
    ap(string.format("CAPTURA k%d frame=%d %d bytes", k, f, #png))
  else
    ap(string.format("CAPTURA k%d frame=%d FALLIDA", k, f))
  end
  guardar(string.format("cgram_k%d_f%04d.bin", k, f), lee(0, 512, TIPO_CGRAM))
  guardar("ppu_k" .. k .. ".txt", ppu_txt(k))
  guardar(string.format("oam_k%d.bin", k), lee(0, 544, TIPO_OAM))
  local v = lee(0, 65536, TIPO_VRAM)
  guardar(string.format("vram_k%d_f%04d.bin", k, f), v)
  ap(string.format("VRAM k%d serie=1 frame=%d (%d bytes)", k, f, #v))
  serie2_pendiente = k
end

local function por_frame()
  frames = frames + 1
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0

  -- serie 2 de la VRAM: en el frame siguiente al vuelco, para comprobar
  -- que el volcado es estable (como en spc_pistas)
  if serie2_pendiente >= 0 then
    local v = lee(0, 65536, TIPO_VRAM)
    guardar(string.format("vram_k%db_f%04d.bin", serie2_pendiente, f - 1), v)
    ap(string.format("VRAM k%d serie=2 frame=%d (%d bytes)",
      serie2_pendiente, f, #v))
    serie2_pendiente = -1
  end

  local modo = tonumber(st["ppu.bgMode"]) or -1
  local vs0 = tonumber(st["ppu.layers[0].vscroll"]) or -1

  ------------------------------------------------- deteccion del partido
  if not en_partido then
    if frames >= 200 and modo == 1 then
      local png = captura_png()
      local tam = png and #png or -1
      if tam >= 4000 and tam <= 9000 then
        en_partido = true
        f_partido = frames
        ap(string.format("PARTIDO detectado en frame=%d (tam=%d, modo=%d, vs0=%s)",
          f, tam, modo, tostring(vs0)))
      elseif frames % 100 == 0 then
        ap(string.format("espera: frame=%d modo=%d tam=%d", f, modo, tam))
      end
    end
    if frames >= FIN_TOPE and not en_partido then
      ap(string.format("FALLO: no se detecto partido en %d frames", frames))
    end
    return false
  end

  ------------------------------------------------- vuelcos a paneo 0
  if #K_INDICES == 0 or vuelcos >= #K_INDICES then
    return false
  end
  if frames >= f_partido + 120 and vs0 == 128
     and frames - ultimo_vuelco >= 400 then
    vuelcos = vuelcos + 1
    ultimo_vuelco = frames
    local k = K_INDICES[vuelcos]
    ap(string.format("VUELCO k%d en frame=%d (vs0=%s)", k, f, tostring(vs0)))
    vuelco(k)
    if vuelcos >= #K_INDICES then
      ap("")
      ap(string.format("RESUMEN: %d frames, %d vuelcos (hechos)",
        f, vuelcos))
    end
  elseif frames >= FIN_TOPE and vuelcos < #K_INDICES then
    ap(string.format("FIN: solo %d de %d vuelcos en %d frames",
      vuelcos, #K_INDICES, frames))
    ap("RESUMEN: parcial")
  end

  -- CGRAM de este frame guardada como "prev" al FINAL: cuando el vuelco se
  -- lee el fichero en el frame f, el contenido sigue siendo el del f-1
  guardar("cgramprev.bin", lee(0, 512, TIPO_CGRAM))
  return false
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)

ap("")
ap("=== spc_demo: partido de atraccion, deteccion por PPU y paneo 0 ===")
