-- spc_demo2.lua - VOLCADO DE LINEA TEMPORAL de la atraccion (una vuelta).
--
-- POR QUE OTRO SCRIPT
-- ===================
-- spc_demo.lua volcaba solo en los momentos a paneo 0 (BG1 vscroll == 128)
-- del primer partido detectado, y salieron SEIS vuelcos de la pista LODGE
-- (dentro (90,132,115), medido en las capturas).  La pista de la REFERENCIA
-- (la azul de la noche: dentro (57,90,123), fuera (49,82,123)) no salio ni
-- una vez, y hay dos hipotesis abiertas que solo se resuelven mirando TODO
-- lo que hay:
--
--   a) la atraccion de testrunner no llega a la pista noche en 900 s, o
--   b) la pista noche si aparece pero su ley de paneo NO es vscroll=128
--      (esa ley se midio en las ocho pistas del menu en espera de saque;
--      la noche puede tener el tilemap con otra base).
--
-- Asi que este script NO filtra por paneo: vuelca captura + VRAM + CGRAM +
-- PPU cada 100 frames desde que detecta el partido hasta el final.
-- pista_reconstruye.py lee hscroll/vscroll del PPU y pinta la pantalla del
-- frame tal cual (no la posicion canonica), asi que cualquier vuelco sirve
-- para reconstruir; despues se alinea la comp contra orig400.png (que ES la
-- noche a paneo 0) por desplazamiento de filas.
--
-- DETECCION (igual que spc_demo.lua): ppu.bgMode == 1 y captura de
-- 4000..9000 bytes; el logotitulo es modo 7 y los menus pesan 20000+.
--
-- INDICE k: 0,1,2,4,5,6,... (SE SALTA EL 3) porque pista_reconstruye.py
-- aplica la banda HDMA modelada solo cuando k==3.
--
-- SALIDA (K:\Documents\Mesen2\LuaScriptData\spc_demo2\)
--   diario.txt              deteccion + una linea por vuelco (con vs0)
--   k<k>_01_fNNNN.png       captura
--   cgram_k<k>_fNNNN.bin    512 bytes
--   vram_k<k>_fNNNN.bin     65536 bytes
--   ppu_k<k>.txt            scrolls reales del frame
--
-- ARRANQUE:
--   Mesen.exe --testrunner spc_demo2.lua "smash.sfc" --timeout=1500

local carpeta = emu.getScriptDataFolder()
local diario = carpeta .. "/diario.txt"

local frames = 0
local en_partido = false
local f_partido = 0
local ultimo_vuelco = -10000
local vuelcos = 0
-- k indices: se salta el 3 (BANDAS de pista_reconstruye.py)
local K_INDICES = {}
for i = 0, 99 do
  if i < 3 then
    K_INDICES[#K_INDICES + 1] = i
  elseif i > 3 then
    K_INDICES[#K_INDICES + 1] = i
  end
end
local CADA = 100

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

local CLAVES_PPU = {
  "ppu.bgMode", "ppu.mainScreenLayers", "ppu.subScreenLayers",
  "ppu.directColorMode", "ppu.hiResMode", "ppu.overscanMode",
  "ppu.screenInterlace", "ppu.mode1Bg3Priority", "ppu.mosaicEnabled",
  "ppu.colorMathEnabled", "ppu.colorMathAddSubscreen",
  "ppu.colorMathSubtractMode", "ppu.colorMathHalveResult",
}

local function ppu_txt(k, f)
  local st = emu.getState()
  local lineas = { "# PPU de la linea temporal del demo, vuelco k" .. k ..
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

-- tipos MEDIDOS (HALLAZGOS 12.2): VRAM del render = 17, CGRAM = 19, OAM = 18
local TIPO_VRAM, TIPO_CGRAM = 17, 19

local function vuelco(k)
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0
  local vs0 = tonumber(st["ppu.layers[0].vscroll"]) or -1

  local png = captura_png()
  if png then
    guardar(string.format("k%d_01_f%05d.png", k, f), png)
  end
  guardar(string.format("cgram_k%d_f%04d.bin", k, f), lee(0, 512, TIPO_CGRAM))
  guardar("ppu_k" .. k .. ".txt", ppu_txt(k, f))
  local v = lee(0, 65536, TIPO_VRAM)
  guardar(string.format("vram_k%d_f%04d.bin", k, f), v)
  ap(string.format("VUELCO k%d frame=%d vs0=%s vram=%d png=%d",
    k, f, tostring(vs0), #v, png and #png or 0))
end

local function por_frame()
  frames = frames + 1
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0

  if not en_partido then
    if frames >= 200 then
      local modo = tonumber(st["ppu.bgMode"]) or -1
      if modo == 1 then
        local png = captura_png()
        local tam = png and #png or -1
        if tam >= 4000 and tam <= 9000 then
          en_partido = true
          f_partido = frames
          ap(string.format("PARTIDO detectado en frame=%d (tam=%d, vs0=%s)",
            f, tam, tostring(st["ppu.layers[0].vscroll"])))
        end
      end
    end
    return false
  end

  if vuelcos >= #K_INDICES then
    return false
  end
  if frames - ultimo_vuelco >= CADA then
    ultimo_vuelco = frames
    vuelcos = vuelcos + 1
    vuelco(K_INDICES[vuelcos])
    if vuelcos >= #K_INDICES then
      ap("RESUMEN: linea temporal completa")
    end
  end
  return false
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)

ap("")
ap("=== spc_demo2: linea temporal del demo, un vuelco cada " .. CADA ..
   " frames ===")
