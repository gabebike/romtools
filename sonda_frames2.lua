-- sonda_frames2.lua: mide la tasa de frames
local carpeta = emu.getScriptDataFolder()
local f = io.open(carpeta .. "/sonda2.txt", "w")
local frames = 0
local t0 = os.clock()
local function on_frame()
  frames = frames + 1
  if f and frames % 10 == 0 then
    f:write(string.format("frame %d t %.2f\n", frames, os.clock() - t0))
    f:flush()
  end
  if frames >= 600 and f then
    f:write(string.format("FINAL %d t %.2f\n", frames, os.clock() - t0))
    f:close()
    f = nil
  end
end
emu.addEventCallback(on_frame, emu.eventType.endFrame)
if f then f:write("registrado\n") f:flush() end
