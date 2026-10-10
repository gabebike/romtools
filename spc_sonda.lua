-- spc_sonda.lua - LA APU ESTA CORRIENDO EN MODO CONSOLA, O LAS LECTURAS?
--
-- POR QUE ESTE SCRIPT
-- ===================
-- spc_saca.lua produjo 30 .spc con la RAM en bloques constantes (0x01, 0x20...)
-- y los 128 registros del DSP todos a 0x4C, que es basura. O la APU no corre en
-- modo consola, o se leen mal. Antes de tocar nada hay que distinguir las dos
-- cosas, y para eso hace falta un valor que se CONOCE de antemano:
--
--   * emu.memType.spcRom son los 64 bytes de la ROM IPL del SPC700: es una ROM
--     de fabrica, igual en todos los SNES. Si al leerla sale lo que dice la
--     especificacion, las lecturas funcionan y el problema es del estado.
--   * Leyendo RAM y DSP DOS VECES (frame 300 y frame 900) se ve si cambian: si
--     son identicos, la APU no esta corriendo en modo consola.
--
-- QUE IMPRIME
-- ===========
-- Todo a sonda.txt: la ROM IPL en hex (para contrastar con la especificacion),
-- los mismos trozos de RAM y de DSP en los dos frames (para comparar pareja a
-- pareja) y el PC del SPC700 en cada uno.
--
-- ARRANQUE (ojo: si Mesen2 ya esta abierto no arranca en modo consola):
--   Mesen.exe --testrunner spc_sonda.lua "smash.sfc" --timeout=40

local carpeta = emu.getScriptDataFolder()
local fichero = carpeta .. "/sonda.txt"

local function ap(s)
  local h = io.open(fichero, "a")
  if h then
    h:write(s)
    h:write("\n")
    h:close()
  end
  print(s)
end

-- lee n bytes y los devuelve en hex, en trozos de 64 (string.char y
-- string.format no admiten tantos argumentos de golpe)
local function hex(dir, n, tipo)
  local partes = {}
  local actual = dir
  local pendiente = n
  while pendiente > 0 do
    local trozo = math.min(pendiente, 64)
    local args = {}
    for i = 1, trozo do
      -- + i - 1: hay que sumar el indice. Sin sumarlo se lee la misma
      -- direccion trozo veces (fallo que tuvo la primera version de spc_saca)
      args[i] = emu.read(actual + i - 1, tipo)
    end
    -- %02X por cada valor: con un solo % y muchos argumentos, string.format
    -- solo imprime el primero, y solo se ve un byte de cada trozo
    local partesTrozo = {}
    for i = 1, trozo do partesTrozo[i] = string.format("%02X", args[i]) end
    partes[#partes + 1] = table.concat(partesTrozo, " ")
    actual = actual + trozo
    pendiente = pendiente - trozo
  end
  return table.concat(partes)
end

local etapa = 0

local function volcar(tag)
  local st = emu.getState()
  ap("=== " .. tag .. "   PC del SPC700 = $"
      .. string.format("%04X", st["spc.pc"]) .. " ===")
  ap("spcRom (64 B): " .. hex(0, 64, emu.memType.spcRom))
  ap("spcRam[0000..003F]: " .. hex(0x000, 64, emu.memType.spcRam))
  ap("spcRam[0800..083F]: " .. hex(0x800, 64, emu.memType.spcRam))
  ap("dsp[00..3F]: " .. hex(0x00, 64, emu.memType.spcDspRegisters))
  ap("dsp[40..7F]: " .. hex(0x40, 64, emu.memType.spcDspRegisters))
  ap("tamanos: spcRom=" .. emu.getMemorySize(emu.memType.spcRom)
      .. "  spcRam=" .. emu.getMemorySize(emu.memType.spcRam)
      .. "  dsp=" .. emu.getMemorySize(emu.memType.spcDspRegisters))
  ap("")
end

local function por_frame()
  -- no hay emu.getFrameCount(): la API son 52 funciones y no esta. El contador
  -- esta DENTRO de getState(), con la clave "frameCount" (lo volco spc_recon)
  local f = tonumber(emu.getState()["frameCount"]) or 0
  if etapa == 0 and f >= 300 then
    etapa = 1
    volcar("frame " .. f)
  elseif etapa == 1 and f >= 900 then
    etapa = 2
    volcar("frame " .. f)
    ap("Si RAM y DSP salen IGUALES en los dos frames, la APU no corre aqui.")
    ap("Si la ROM IPL no cuadra con la especificacion, el lector esta mal.")
  end
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
