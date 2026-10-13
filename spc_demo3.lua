-- spc_demo3.lua - SONDEO DEL CICLO DE ATRACCION, ENTERO Y BARATO.
--
-- POR QUE OTRO SCRIPT (Y POR QUE YA NO SE DUDA)
-- ============================================
-- Los dos intentos anteriores (spc_demo y spc_demo2) volcaron los PRIMEROS
-- ~10000 frames del arranque y salio la pista LODGE (68 vuelcos) y la del
-- templo (3): NINGUNO de la pista noche, que es la que hace falta para
-- fondo_noche.png.  Antes de conjeturar se midio donde salia de verdad esa
-- pista:
--
--   * orig400.png == m7probe/t00398..t00405 (diferencia 0 px) y m7probe
--     contiene 2400 capturas seguidas de esa pista.
--   * m7probe/M7match.txt: "NAVEGANDO Y REGISTRANDO" y "botones que
--     ACEPTAN: NINGUNO" - o sea, NO navego nada: el script se cargo a mano
--     en la GUI (Debugger -> Scripting -> Load -> Play) y el partido que
--     vio fue el demo tal cual, sin tocar nada.
--   * Clave: en la GUI el contador de m7probe ("frame 30, 60, ...") es del
--     SCRIPT, no del emulador: el ROM llevaba ya un tiempo corriendo el
--     demo cuando se dio a Play.  En testrunner el script arranca en el
--     encendido, asi que ve el INICIO del ciclo (partido 1 = LODGE, menu,
--     partido 2 = templo) y la noche esta mas adelante.
--
-- O sea: la pista del demo no es aleatoria, es que los sondeos anteriores
-- solo miraban los primeros ~17 minutos de emulador.  Este script recorre
-- el ciclo ENTERO sin volcar VRAM (que es lo que hacia tan lento el
-- anterior: 65536 lecturas por vuelco), solo:
--
--   * cada 60 frames:  checksum de la CGRAM (512 lecturas) + vs0 + modo +
--     tamano de captura, en una linea del diario.
--   * al VER un partido nuevo (transicion a modo 1 con captura de
--     4000..9000 bytes): guarda captura + CGRAM completa + PPU, para
--     identificar la pista offline por su color dominante.
--
-- Con eso se sabe EN QUE FRAME empieza y termina cada partido del ciclo y
-- cual es la pista de cada uno.  Despues, un script focalizado (spc_demo4)
-- vuelca VRAM x2 + OAM + captura en los momentos a paneo 0 (vs0 == 128) DEL
-- PARTIDO DE LA NOCHE, usando los frames que salgan de aqui (testrunner es
-- determinista: los dos sondeos anteriores detectaron el primer partido en
-- el frame 456/457).
--
-- SALIDA (K:\Documents\Mesen2\LuaScriptData\spc_demo3\)
--   diario.txt              una linea por sondeo + eventos de partido nuevo
--   parte_k<k>_fNNNNNN.png  captura identificadora del partido k
--   cgram_k<k>_fNNNNNN.bin  512 bytes, la CGRAM de esa captura
--   ppu_k<k>.txt            scrolls/mode de esa captura
--
-- ARRANQUE:
--   Mesen.exe --testrunner spc_demo3.lua "smash.sfc" --timeout=14000

local carpeta = emu.getScriptDataFolder()
local diario = carpeta .. "/diario.txt"

local REG = 60            -- frames entre sondeos
local MAX_CAPTURAS = 300  -- techo de capturas identificadoras de partido

local frames = 0
local ultimo_reg = 0
local en_partido = false
local capturas = 0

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

-- tipos MEDIDOS (HALLAZGOS 12.2): CGRAM = 19
local TIPO_CGRAM = 19

-- checksum barato y determinista de la CGRAM, para ver cambios de paleta
-- en el log sin guardar los 512 bytes
local function cgram_sum()
  local s = 0
  for i = 0, 511 do
    s = (s + emu.read(i, TIPO_CGRAM) * ((i % 251) + 1)) % 1073741824
  end
  return s
end

local CLAVES_PPU = {
  "ppu.bgMode", "ppu.mainScreenLayers", "ppu.subScreenLayers",
  "ppu.directColorMode", "ppu.hiResMode", "ppu.overscanMode",
  "ppu.screenInterlace", "ppu.mode1Bg3Priority", "ppu.mosaicEnabled",
  "ppu.colorMathEnabled", "ppu.colorMathAddSubscreen",
  "ppu.colorMathSubtractMode", "ppu.colorMathHalveResult",
}

local function ppu_txt(k, f)
  local st = emu.getState()
  local lineas = { "# PPU del sondeo del demo, captura de partido k" .. k ..
    "  (frame " .. tostring(f) .. ")" }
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

local function por_frame()
  frames = frames + 1
  if frames - ultimo_reg < REG then
    return false
  end
  ultimo_reg = frames

  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0
  local modo = tonumber(st["ppu.bgMode"]) or -1
  local vs0 = tonumber(st["ppu.layers[0].vscroll"]) or -1

  local png = captura_png()
  local tam = png and #png or -1
  local es_partido = (modo == 1 and tam >= 4000 and tam <= 9000)

  if es_partido and not en_partido then
    en_partido = true
    capturas = capturas + 1
    if capturas <= MAX_CAPTURAS then
      guardar(string.format("parte_k%d_f%06d.png", capturas, f), png)
      guardar(string.format("cgram_k%d_f%06d.bin", capturas, f),
        lee(0, 512, TIPO_CGRAM))
      guardar(string.format("ppu_k%d.txt", capturas), ppu_txt(capturas, f))
      ap(string.format("PARTIDO %d nuevo en frame=%d (tam=%d vs0=%d)",
        capturas, f, tam, vs0))
    end
  elseif not es_partido then
    en_partido = false
  end

  ap(string.format("f=%d modo=%d vs0=%d tam=%d csum=%d",
    f, modo, vs0, tam, cgram_sum()))
  return false
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)

ap("")
ap("=== spc_demo3: sondeo del ciclo de atraccion entero, REG=" .. REG .. " ===")
