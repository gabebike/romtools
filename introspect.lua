local f = io.open(emu.getScriptDataFolder() .. "/enums.txt", "w")
local function volcar(nombre, t)
  f:write("=== " .. nombre .. " ===\n")
  local claves = {}
  for k, v in pairs(t) do claves[#claves+1] = tostring(k) .. " = " .. tostring(v) end
  table.sort(claves)
  f:write(table.concat(claves, "\n") .. "\n")
end
volcar("callbackType", emu.callbackType)
volcar("eventType", emu.eventType)
volcar("memType", emu.memType)
f:close()
local g = io.open(emu.getScriptDataFolder() .. "/listo.txt", "w"); g:write("ok"); g:close()
