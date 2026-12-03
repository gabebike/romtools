-- ping24.lua - LA TABLA DE GOLPES EN RAM BAJA.
-- En $81:B439 se lee, con X sacado de la pila:
--     $7E0001,X  -> impulso vertical del balon (byte, se multiplica por 16)
--     $7E0002,X  -> gravedad actual   ($0126 y $0128)
--     $7E0003,X  -> gravedad objetivo ($012A)
-- Aqui se vuelca la zona de RAM baja donde vive esa tabla para poder
-- reconstruirla entera (tipos de golpe, saque, etc.).

local dir = emu.getScriptDataFolder()
local done = false

local function w(t)
  local h = io.open(dir .. "/tabla.txt", "a")
  if h then h:write(t .. "\n"); h:close() end
end

local function dump(f)
  w(string.format("=== frame %d ===", f))
  for base = 0x0000, 0x00F0, 16 do
    local row = {}
    for i = 0, 15 do
      local v = emu.read(base + i, emu.memType.snesWorkRam)
      row[#row + 1] = string.format("%02X", v)
    end
    local asc = {}
    for i = 0, 15 do
      local v = emu.read(base + i, emu.memType.snesWorkRam)
      asc[#asc + 1] = (v >= 32 and v < 127) and string.char(v) or "."
    end
    w(string.format("%04X  %s  %s", base, table.concat(row, " "), table.concat(asc)))
  end
end

local function tick()
  local f = tonumber(emu.getState()["frameCount"]) or 0
  if not done and f >= 2405 then
    done = true
    dump(f)
    return false
  end
  return false
end

emu.addEventCallback(tick, emu.eventType.endFrame)
