-- ping25.lua - LA TABLA DE GOLPES (direccion real).
-- $81:B439  LDA $7E0001,X   -> impulso vertical
-- $81:B472  LDA $7E0003,X   -> gravedad objetivo
-- El volcado de $0000-$00FF no contiene esos valores, asi que X debe apuntar
-- mas arriba.  Aqui se engancha la ejecucion y se registra X junto con los
-- bytes que realmente lee la instruccion.

local dir = emu.getScriptDataFolder()
local n = 0

local function w(t)
  local h = io.open(dir .. "/tabla2.txt", "a")
  if h then h:write(t .. "\n"); h:close() end
end

local function cb(addr, value, flags)
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0
  if f < 2300 or f > 2700 then return end
  n = n + 1
  if n > 40 then return end
  local x = (tonumber(st["cpu.x"]) or 0) & 0xFFFF
  local b1 = emu.read((0x0001 + x) & 0x1FFFF, emu.memType.snesWorkRam)
  local b2 = emu.read((0x0002 + x) & 0x1FFFF, emu.memType.snesWorkRam)
  local b3 = emu.read((0x0003 + x) & 0x1FFFF, emu.memType.snesWorkRam)
  local b0 = emu.read((0x0000 + x) & 0x1FFFF, emu.memType.snesWorkRam)
  w(string.format("fr=%d  pc=%02X:%04X  X=%04X  [%04X]=%02X %02X %02X %02X",
    f, tonumber(st["cpu.k"]) or 0, tonumber(st["cpu.pc"]) or 0, x,
    (0x0001 + x) & 0xFFFF, b0, b1, b2, b3))
end

local function tick()
  local f = tonumber(emu.getState()["frameCount"]) or 0
  if f > 2701 then return false end
  return false
end

local ok, err = pcall(function()
  emu.addMemoryCallback(cb, emu.callbackType.exec, 0x81B439, 0x81B439,
    emu.cpuType.snes, emu.memType.snesMemory)
end)
if not ok then w("ERROR: " .. tostring(err)) end

emu.addEventCallback(tick, emu.eventType.endFrame)
