-- t_sonda.lua - prueba minima del testrunner
local dir = emu.getScriptDataFolder()
local function w(n, t)
  local h = io.open(dir .. "/" .. n, "w")
  if h then h:write(t); h:close() end
end
w("arrancado.txt", "ok\n")
local frames = 0
local function tick()
  frames = frames + 1
  if frames == 10 then
    w("listo.txt", "frames=" .. tostring(emu.getState()["frameCount"]) .. "\n")
    return false
  end
  return false
end
emu.addEventCallback(tick, emu.eventType.endFrame)
