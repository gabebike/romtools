-- prueba_viva.lua - QUE ESCRITURAS SE VEN EN PANTALLA? (CGRAM, OAM, VRAM)
--
-- Correccion medida: la conclusion "tipo 21 = VRAM" de la manana se apoyaba
-- en un 60,6 % que era la TRANSICION natural del titulo (wipe diagonal hacia
-- frame ~1140), no un efecto de escritura: en la ventana limpia del titulo
-- (barrido_dirs, frames 884-1098) NINGUNA direccion de VRAM afecta a la
-- pantalla al escribirla.  Este script decide si eso es "emu.write no llega
-- al PPU" o "la VRAM se re-sube cada frame":
--
--   fase A (900):  escribe 16 bytes 0xFF en CGRAM (tipo 19, colores 1-8 de
--                  la paleta 0) y captura.  Si el cielo cambia de color,
--                  tipo 19 es VIVO.
--   fase B (940):  destruye el OAM (tipo 18, 544 bytes 0xFF) y captura.  Si
--                  desaparecen los sprites, tipo 18 es VIVO.
--   fase C (980):  escribe 0xFF x 256 en VRAM (tipo 21, 0x4800) EN CADA
--                  FRAME durante 20 frames y captura cada 2.  Si ALGUNA
--                  captura sale corrompida, la escritura llega pero el
--                  juego la re-sube; si todas salen limpias, la escritura
--                  no llega al PPU.
--
-- Todos los efectos se restauran tras cada captura.
--
-- ARRANQUE:
--   Mesen.exe --testrunner prueba_viva.lua "smash.sfc" --timeout=45

local carpeta = emu.getScriptDataFolder()
local DIR_VRAM = 0x4800

local lineas = {}
local function ap(s)
  lineas[#lineas + 1] = s
  print(s)
  local h = io.open(carpeta .. "/log.txt", "w")
  if h then h:write(table.concat(lineas, "\n")); h:write("\n"); h:close() end
end

local function guardar(nombre, cuerpo)
  local h = io.open(carpeta .. "/" .. nombre, "wb")
  if h then h:write(cuerpo); h:close() return true end
  return false
end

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

local function escribe(dir, cuerpo, tipo)
  for i = 0, #cuerpo - 1 do
    local ok = pcall(emu.write, dir + i, cuerpo:byte(i + 1), tipo)
    if not ok then
      ap("  emu.write FALLA en " .. tostring(dir + i) .. " tipo " .. tostring(tipo))
      return false
    end
  end
  return true
end

local function captura(nombre)
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if ok and type(png) == "string" then guardar(nombre, png) end
end

local orig_cgram = ""
local orig_oam = ""
local orig_vram = ""
local frames = 0
local fase = "A"

local function por_frame()
  frames = frames + 1

  -- fase A: CGRAM
  if frames == 899 then
    orig_cgram = lee(2, 16, 19)
    ap("A: CGRAM original: listo")
    return true
  end
  if frames == 900 then
    captura("a_base.png")
    escribe(2, string.rep(string.char(0xFF), 16), 19)
    ap("A: 16 bytes 0xFF escritos en CGRAM (tipo 19)")
    return true
  end
  if frames == 908 then
    captura("a_despues.png")
    escribe(2, orig_cgram, 19)
    ap("A: CGRAM restaurada")
    return true
  end

  -- fase B: OAM
  if frames == 939 then
    orig_oam = lee(0, 544, 18)
    return true
  end
  if frames == 940 then
    captura("b_base.png")
    escribe(0, string.rep(string.char(0xFF), 544), 18)
    ap("B: OAM destruido (tipo 18)")
    return true
  end
  if frames == 948 then
    captura("b_despues.png")
    escribe(0, orig_oam, 18)
    ap("B: OAM restaurado")
    return true
  end

  -- fase C: VRAM cada frame
  if frames == 979 then
    orig_vram = lee(DIR_VRAM, 256, 21)
    return true
  end
  if frames >= 980 and frames <= 999 then
    escribe(DIR_VRAM, string.rep(string.char(0xFF), 256), 21)
    if (frames - 980) % 2 == 0 then
      captura(string.format("c_%04d.png", frames))
    end
    return true
  end
  if frames == 1000 then
    escribe(DIR_VRAM, orig_vram, 21)
    ap("C: VRAM restaurada")
    ap("hecho")
    return false
  end

  return true
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
