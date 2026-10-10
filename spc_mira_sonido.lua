-- spc_mira_sonido.lua - SE ENVIAN ORDENES DE MUSICA? SUENA ALGO ALGUNA VEZ?
--
-- POR QUE ESTE SCRIPT
-- ===================
-- De los 30 .spc volcados, 28 salen en silencio digital (-inf dBFS) al
-- convertirlos: el modo atraccion no suena. Antes de concluir nada hay que
-- mirar las dos mitades del camino del sonido:
--
--   1. El CPU (65816) escribe en $2140-$2143 para mandarle ordenes al SPC700
--      (poner cancion, disparar efecto). Si no escribe nada, no hay ordenes y
--      el silencio es del juego. -> callback de ESCRITURA en esos registros.
--   2. El DSP (dentro de la APU) solo suena si hay voces keyoneadas (KON) y
--      volumen maestro (MVOLL/MVOLR). -> muestreo cada 60 frames.
--
-- Las dos cosas a la vez en el mismo fichero, para poder cruzarlas: si el
-- juego manda "empieza la cancion 5" y el DSP nunca keyonea, el problema no
-- esta donde parece.
--
-- QUE IMPRIME
-- ===========
--   * cada escritura a $2140-$2143: frame, puerto, valor
--   * cada 60 frames: KON, MVOL, FLG, ENDX y los ENVX de las 8 voces
--   Al final, cuantas escrituras ha habido y si alguna vez hubo voces.
--
-- ARRANQUE (si Mesen2 GUI esta abierto, no arranca en modo consola):
--   Mesen.exe --testrunner spc_mira_sonido.lua "smash.sfc" --timeout=60

local carpeta = emu.getScriptDataFolder()
local fichero = carpeta .. "/sonido.txt"

local escrituras = 0
local voces_alguna_vez = 0
local frames_sonando = 0
local muestras = 0

local function ap(s)
  local h = io.open(fichero, "a")
  if h then
    h:write(s)
    h:write("\n")
    h:close()
  end
  print(s)
end

local function ap_frame()
  local m = io.open(fichero, "a")
  if m then m:close() end
end

-- La API de Mesen2 lee los argumentos del FINAL de la PILA: el callback va
-- PRIMERO. Es decir emu.addEventCallback(fn, tipo) y
-- emu.addMemoryCallback(fn, tipo, ini, fin, cpu, memoria).
--
-- El ORDEN de los argumentos que recibe el callback no esta escrito en ningun
-- sitio que hayamos leido, asi que se admite cualquiera de los dos y se
-- comprueba cual es la direccion: solo $2140-$2143 puede ser la direccion aqui.
local function escritura_apu(a, b)
  local dir, valor = a, b
  if not (a >= 0x2140 and a <= 0x2143) and (b >= 0x2140 and b <= 0x2143) then
    dir, valor = b, a
  end
  escrituras = escrituras + 1
  if escrituras <= 60 or escrituras % 10 == 0 then
    ap(string.format("ESCRITURA APU  puerto $%04X = $%02X  (frame %d, #%d)",
      dir, valor & 0xFF, tonumber(emu.getState()["frameCount"]) or 0, escrituras))
  end
end

-- memoria: emu.memType.snesRegister son los registros PPU/CPU ($2100-$21FF),
-- y $2140-$2143 son los 4 puertos CPU<->APU.
emu.addMemoryCallback(escritura_apu, emu.callbackType.write,
  0x2140, 0x2143, emu.cpuType.snes, emu.memType.snesRegister)

local etapa = 0

local function por_frame()
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0

  if f % 60 == 0 then
    muestras = muestras + 1
    -- registros globales del DSP (lee emu.read(dir, tipo))
    local kon = emu.read(0x4C, emu.memType.spcDspRegisters)
    local mvoll = emu.read(0x0C, emu.memType.spcDspRegisters)
    local mvolr = emu.read(0x1C, emu.memType.spcDspRegisters)
    local flg = emu.read(0x6C, emu.memType.spcDspRegisters)
    local endx = emu.read(0x7C, emu.memType.spcDspRegisters)
    local envx = {}
    for v = 0, 7 do
      envx[v] = emu.read(0x08 + v * 16, emu.memType.spcDspRegisters)
    end
    local hay = kon ~= 0
    if hay then
      voces_alguna_vez = voces_alguna_vez + 1
      frames_sonando = frames_sonando + 60
    end
    if hay or muestras % 10 == 0 then
      ap(string.format(
        "DSP frame=%d KON=$%02X MVOL=%d/%d FLG=$%02X ENDX=$%02X ENVX=%d,%d,%d,%d,%d,%d,%d,%d",
        f, kon, mvoll, mvolr, flg, endx,
        envx[0], envx[1], envx[2], envx[3], envx[4], envx[5], envx[6], envx[7]))
    end
  end

  if etapa == 0 and f >= 3600 then
    etapa = 1
    ap("")
    ap(string.format(
      "RESUMEN tras %d frames (1 minuto PAL): escrituras en $2140-43 = %d, muestras DSP = %d, con voces = %d",
      f, escrituras, muestras, voces_alguna_vez))
    if escrituras == 0 then
      ap("=> el CPU no manda NADA a la APU: no hay ordenes de sonido.")
    elseif voces_alguna_vez == 0 then
      ap("=> llegan ordenes pero el DSP nunca keyonea: el silencio esta en la APU.")
    else
      ap("=> hay voces sonando en algun momento: se puede rippear.")
    end
  end
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
