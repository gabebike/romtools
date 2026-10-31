-- diag_lua.lua - que claves trae getState() y con que argumentos llama
-- Mesen2 a los callbacks de memoria.  Corre 400 frames, vuelca y termina.
local carpeta = emu.getScriptDataFolder()
local frames = 0
local n = 0

local function esc(t)
  local h = io.open(carpeta .. "/diag.txt", "a")
  if h then h:write(t .. "\n"); h:close() end
  print(t)
end

local function cb(...)
  n = n + 1
  if n <= 6 then
    local partes = {}
    for i = 1, select("#", ...) do
      partes[i] = tostring(select(i, ...))
    end
    esc("CB args(" .. select("#", ...) .. "): " .. table.concat(partes, " | "))
  end
end

local function por_frame()
  frames = frames + 1
  if frames == 200 then
    local st = emu.getState()
    local ks = {}
    for k, _ in pairs(st) do ks[#ks + 1] = tostring(k) end
    table.sort(ks)
    esc("getState keys: " .. table.concat(ks, ", "))
    if type(st["cpu"]) == "table" then
      local kc = {}
      for k, _ in pairs(st["cpu"]) do kc[#kc + 1] = tostring(k) end
      table.sort(kc)
      esc("cpu keys: " .. table.concat(kc, ", "))
    end
    esc("callback registrado en $7E:0110")
    pcall(function()
      emu.addMemoryCallback(cb, emu.callbackType.write, emu.memType.snesMemory, 0x7E0110, 0x7E0110)
    end)
  end
  if frames >= 400 then
    esc("FIN")
    return false
  end
  return false
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
