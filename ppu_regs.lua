-- ppu_regs.lua - LEE LOS REGISTROS DEL PPU DEL BUS DE CPU (verdad dura)
--
-- Por que existe: getState() da tilemapAddress/chrAddress, pero renderizando
-- con ellos la VRAM da ruido ni siquiera en la pantalla de titulo (scroll 0).
-- Aqui se leen los registros fisicos del PPU ($2105..$2114, $2123..$2133)
-- por el bus de CPU, que es lo que el juego escribio de verdad.
--
-- Se guardan tambien los valores de getState() para compararlos.
--
-- ARRANQUE:
--   Mesen.exe --testrunner ppu_regs.lua "smash.sfc" --timeout=25

local carpeta = emu.getScriptDataFolder()

local REGS = {
  { 0x2105, "BGMODE" }, { 0x2106, "MOSAIC" },
  { 0x2107, "BG1SC" }, { 0x2108, "BG2SC" },
  { 0x2109, "BG3SC" }, { 0x210A, "BG4SC" },
  { 0x210B, "BG12NBA" }, { 0x210C, "BG34NBA" },
  { 0x210D, "BG1HOFS_latch" }, { 0x210E, "BG1VOFS_latch" },
  { 0x210F, "BG2HOFS_latch" }, { 0x2110, "BG2VOFS_latch" },
  { 0x2111, "BG3HOFS_latch" }, { 0x2112, "BG3VOFS_latch" },
  { 0x2113, "BG4HOFS_latch" }, { 0x2114, "BG4VOFS_latch" },
  { 0x2123, "W12SEL" }, { 0x2124, "W34SEL" },
  { 0x2125, "WOBJSEL" }, { 0x2126, "WH0" }, { 0x2127, "WH1" },
  { 0x2128, "WH2" }, { 0x2129, "WH3" },
  { 0x212A, "WBGLOG" }, { 0x212B, "WOBJLOG" },
  { 0x212C, "TM" }, { 0x212D, "TS" },
  { 0x212E, "TMW" }, { 0x212F, "TSW" },
  { 0x2130, "CGWSEL" }, { 0x2131, "CGADSUB" },
  { 0x2132, "COLDATA" }, { 0x2133, "SETINI" },
}

local lineas = {}
local function ap(s)
  lineas[#lineas + 1] = s
  print(s)
end

local frames = 0

local function por_frame()
  frames = frames + 1
  if frames ~= 900 then
    return frames < 900
  end
  ap("=== registros del PPU leidos del bus de CPU (frame 900) ===")
  for _, r in ipairs(REGS) do
    local ok, v = pcall(emu.read, r[1], 0)
    ap(string.format("  $%04X %-16s = %s", r[1], r[2],
      ok and string.format("%d (0x%02X)", v, v) or "NO SE PUEDE LEER"))
  end
  local st = emu.getState()
  ap("")
  ap("=== lo que dice getState() ===")
  local claves = {
    "ppu.bgMode", "ppu.mainScreenLayers", "ppu.subScreenLayers",
    "ppu.colorMathEnabled", "ppu.colorMathAddSubscreen",
    "ppu.colorMathHalveResult", "ppu.mode1Bg3Priority",
  }
  for _, k in ipairs(claves) do
    ap(string.format("  %-32s = %s", k, tostring(st[k])))
  end
  for n = 0, 3 do
    for _, c in ipairs({ "tilemapAddress", "chrAddress", "hscroll",
                         "vscroll", "largeTiles", "doubleWidth",
                         "doubleHeight" }) do
      local k = string.format("ppu.layers[%d].%s", n, c)
      ap(string.format("  %-32s = %s", k, tostring(st[k])))
    end
  end
  local h = io.open(carpeta .. "/ppu_regs.txt", "w")
  if h then h:write(table.concat(lineas, "\n")); h:write("\n"); h:close() end
  ap("hecho")
  return false
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
