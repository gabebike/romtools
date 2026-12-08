-- sonda_dive.lua - carga smash_11.mss en el primer exec y vuelca el estado.
-- Uso: Mesen.exe --testRunner sonda_dive.lua smash.sfc
local OUT = "C:/Users/gab3/AppData/Local/Temp/opencode/dive_probe.log"
local MSS = "R:/Documents/Mesen2/SaveStates/smash_11.mss"

local f = io.open(OUT, "w")
local function log(s)
  if f then f:write(s .. "\n"); f:flush() end
  print(s)
end
local function u8(a) return emu.read(a, emu.memType.snesWorkRam) end
local function u16(a) return u8(a) | (u8(a + 1) << 8) end
local function s16(a)
  local v = u16(a)
  if v >= 0x8000 then v = v - 0x10000 end
  return v
end

local cargado = false
local frames = 0

local function volcar()
  local fc = tonumber(emu.getState()["frameCount"]) or -1
  log(string.format(
    "f=%d 014E=%04X 1402=%04X 1470=%04X 1070=%04X D2=%02X 14B8=%04X",
    fc, u16(0x014E), u16(0x1402), u16(0x1470), u16(0x1070), u8(0xD2), u16(0x14B8)))
  for p = 1, 2 do
    local b = 0x1000 + (p - 1) * 0x30
    log(string.format(
      "  P%d st=%04X pos=(%d,%d) v=(%d,%d) 1076=%04X 1094=%04X 1098=%04X char=%04X",
      p, u16(b + 0x02), s16(b + 0x2B), s16(b + 0x2F),
      s16(b + 0x1E), s16(b + 0x22), u16(b + 0x76),
      u16(b + 0x94), u16(b + 0x98), u16(b + 0x70)))
  end
  log(string.format(
    "  BALL pos=(%d,%d) h=%d v=(%d,%d,%d) 0126=%d",
    s16(0x142B), s16(0x142F), u16(0x1433),
    s16(0x141E), s16(0x1422), s16(0x1426), s16(0x0126)))
end

local function on_frame()
  if not cargado then return end
  frames = frames + 1
  if frames <= 5 or frames % 30 == 0 then volcar() end
  if frames >= 300 then
    log("fin")
    emu.stop(0)
  end
end

local function on_exec()
  if cargado then return end
  cargado = true
  local st = io.open(MSS, "rb")
  if not st then log("NO MSS") return end
  local datos = st:read("a")
  st:close()
  local ok, err = pcall(emu.loadSavestate, datos)
  log("loadSavestate ok=" .. tostring(ok) .. " err=" .. tostring(err))
  log("frame=" .. tostring(tonumber(emu.getState()["frameCount"]) or -1))
  volcar()
end

emu.addMemoryCallback(on_exec, emu.callbackType.exec, 0x008000, 0x008000,
  emu.cpuType.snes, emu.memType.snesMemory)
emu.addEventCallback(on_frame, emu.eventType.endFrame)
log("callback registrado")
