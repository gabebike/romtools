-- sonda_frames.lua: comprueba que el callback de frames avanza
local carpeta = emu.getScriptDataFolder()
local f = io.open(carpeta .. "/sonda.txt", "w")
local frames = 0
local function on_frame()
  frames = frames + 1
  if f and frames % 100 == 0 then
    f:write("frame " .. frames .. "\n")
    f:flush()
  end
  if frames == 60 then
    pcall(function() emu.setInput({ ["start"] = true }, 0) end)
  end
  if frames >= 400 and f then
    f:write("FINAL " .. frames .. "\n")
    f:close()
    f = nil
  end
end
emu.addEventCallback(on_frame, emu.eventType.endFrame)
if f then f:write("registrado\n") f:flush() end
