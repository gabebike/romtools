-- traza_pelota.lua - QUIEN ESCRIBE LA PELOTA, INSTRUCCION POR INSTRUCCION.
--
-- Por que existe: el desensamblado estatico de $02F72C da la SECUENCIA de
-- saque (una maquina de estados que copia $1D00..$1D16 a $0110..$0116), pero
-- no dice cual es la rutina que integra la fisica cada frame.  Aqui se ponen
-- callbacks de ESCRITURA sobre el estado de la pelota y se registra el PC de
-- la instruccion que escribe: eso da la lista exacta de rutinas.
--
-- SALIDA: traza.txt    frame | pc | direccion | valor (16 bits)
--         valores.txt frame | $0110..$011B (12 bytes)
-- ARRANQUE: Mesen.exe --testrunner traza_pelota.lua "smash.sfc" --timeout=600

local carpeta = emu.getScriptDataFolder()
local frames = 0
local activo = false
local terminado = false
local n_escrituras = 0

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

local DESDE_FRAME = 2400
local HASTA_FRAME = 2760

-- estado de la pelota: la ultima corrida demostro que $0110-$011A NO se
-- escribe durante el rally (era el staging del saque).  Vamos por la entrada
-- del balon en la lista de trabajo del motor de sprites: $05A0 (4 bytes:
-- x, y, tile, attr) y $05A4 (sombra).
local DIRS = { 0x059E, 0x059F, 0x05A0, 0x05A1, 0x05A2, 0x05A3,
               0x05A4, 0x05A5, 0x05A6, 0x05A7 }

local function esc(nombre, texto, modo)
  local h = io.open(carpeta .. "/" .. nombre, modo or "w")
  if h then h:write(texto); h:close(); return true end
  return false
end

local function ap(s)
  esc("diario.txt", s .. "\n", "a")
  print(s)
end

local function en_encuesta()
  for _, p in ipairs(pulsaciones) do
    if frames >= p[1] and frames <= p[2] then
      pcall(function() emu.setInput({ [p[3]] = true }, 0) end)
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
  if adaptado or activo or frames < ADAPTA_DESDE or frames > ADAPTA_HASTA then return end
  if (frames - ADAPTA_DESDE) % ADAPTA_PASO ~= 0 then return end
  local f = tonumber(emu.getState()["frameCount"]) or 0
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" then return end
  if #png >= 20000 and adaptas < ADAPTA_TOPE then
    adaptas = adaptas + 1
    ventana_adapta = { frames + 1, frames + 21 }
    ap(string.format("adaptativo frame=%d tam=%d (menu) -> aprieta", f, #png))
  elseif #png >= 3000 then
    adaptado = true
    ventana_adapta = nil
    ap(string.format("adaptativo frame=%d tam=%d (juego)", f, #png))
  end
end

-- el PC de la instruccion que esta escribiendo.
-- OJO: getState() de Mesen2 devuelve las claves PLANAS ("cpu.pc"), no una
-- tabla anidada: st["cpu"]["pc"] es nil y salia FFFFFFFF en toda la traza.
local function pc()
  local ok, st = pcall(function() return emu.getState() end)
  if ok and type(st) == "table" then
    return tonumber(st["cpu.pc"]) or -1
  end
  return -1
end

local function al_escribir(addr, value, flags)
  if not activo then return end
  local f = tonumber(emu.getState()["frameCount"]) or 0
  n_escrituras = n_escrituras + 1
  esc("traza.txt", string.format("%d %06X %04X %04X\n",
    f, pc(), addr, value), "a")
end

local function por_frame()
  if terminado then return false end
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0
  adaptativo()

  if not activo and adaptado and f >= DESDE_FRAME then
    activo = true
    ap("TRAZA desde frame=" .. f)
  end

  if activo then
    local v = {}
    for i = 0, 11 do
      v[i + 1] = string.format("%04X", emu.read(0x059E + i, emu.memType.snesWorkRam) or 0)
    end
    esc("valores.txt", string.format("%d %s\n", f, table.concat(v, " ")), "a")
    if f >= HASTA_FRAME then
      terminado = true
      esc("listo.txt", string.format("traza: %d escrituras\n", n_escrituras))
      ap(string.format("LISTO escrituras=%d", n_escrituras))
      return false
    end
  end
  return false
end

-- FIRMA REAL DE MESEN2 (Core/Debugger/LuaApi.cpp + LuaCallHelper.cpp):
--   emu.addMemoryCallback(fn, callbackType, INICIO, FIN, cpuType, memType)
-- Los parametros se leen DEL FINAL HACIA ATRAS (ReadInteger hace pop del
-- tope), asi que el orden de la llamada es el inverso del de la firma C++.
-- Con 4 argumentos Mesen rellena con nil y acaba registrando 15..0x0500:
-- por eso la corrida anterior dio "0 escrituras" y no era verdad.
for _, d in ipairs(DIRS) do
  local ok, err = pcall(function()
    emu.addMemoryCallback(al_escribir, emu.callbackType.write,
      d, d, emu.cpuType.snes, emu.memType.snesWorkRam)
  end)
  if not ok then ap("ERROR registrando $" .. string.format("%04X", d) .. ": " .. tostring(err)) end
end

emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)
emu.addEventCallback(por_frame, emu.eventType.endFrame)
