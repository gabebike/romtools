-- vuelca_rejilla.lua
-- Vuelca la rejilla de terreno 64x64 de WRAM ($7E9000, 4096 bytes) y
-- verifica en vivo el clasificador de zona ($01:98A7) contra la pelota.
--
-- Uso en Mesen 2:
-- Mesen.exe --testrunner "R:\Documents\Proyecto predeterminado\romtools\vuelca_rejilla.lua" "R:\win\Smash Tennis (Europe).sfc" --timeout=300

local carpeta = emu.getScriptDataFolder()
local frames = 0

local rej_file = io.open(carpeta .. "/rejilla.bin", "wb")
local log_file = io.open(carpeta .. "/rejilla.log", "w")
if log_file then
  log_file:write("frame,addr,val\n")
  log_file:flush()
end
print("[vuelca_rejilla] ficheros en: " .. carpeta)

local function get_u8(addr)
  return emu.read(addr, emu.memType.snesMemory)
end

local function get_u16(addr)
  return emu.readWord(addr, emu.memType.snesMemory)
end

local pulsaciones = {
  { 700, 720, "start", "titulo -> menu" },
  { 950, 970, "start", "Exhibition" },
  { 1150, 1165, "down", "GAME SELECT: bajar 1" },
  { 1180, 1195, "down", "GAME SELECT: bajar 2 -> Com vs Com" },
}

local function inputs_auto()
  for _, p in ipairs(pulsaciones) do
    if frames >= p[1] and frames <= p[2] then
      pcall(function() emu.setInput({ [p[3]] = true }, 0) end)
      return
    end
  end
  if frames >= 1250 and frames <= 2300 and (frames % 120 == 0) then
    pcall(function() emu.setInput({ ["start"] = true }, 0) end)
  end
end

local function log(s)
  if log_file then log_file:write(s) end
end

local volcado_hecho = false
local cierres = 0

local function volcar_rejilla(etiqueta)
  if not rej_file then return end
  local histograma = {}
  local bytes = {}
  for i = 0, 4095 do
    local v = get_u8(0x7E9000 + i)
    bytes[#bytes + 1] = string.char(v)
    histograma[v] = (histograma[v] or 0) + 1
  end
  rej_file:write(table.concat(bytes))
  rej_file:flush()
  -- resumen legible
  local partes = {}
  for k, n in pairs(histograma) do
    partes[#partes + 1] = string.format("%d:%d", k, n)
  end
  table.sort(partes)
  local resumen = string.format("[vuelca_rejilla] %s histograma(%s)\n", etiqueta, table.concat(partes, " "))
  print(resumen)
  log(resumen)
  log_file:flush()
end

local function on_frame()
  frames = frames + 1
  pcall(inputs_auto)

  if frames % 600 == 0 then
    print(string.format("[vuelca_rejilla] vivo en frame %d", frames))
    if log_file then log_file:flush() end
  end

  -- Volcar la rejilla cuando el partido ya esta estable (>=2400)
  if frames == 2400 and not volcado_hecho then
    volcado_hecho = true
    volcar_rejilla("f2400")
    local d4 = get_u8(0x7E00D4)
    local d2 = get_u8(0x7E00D2)
    local s0106 = get_u16(0x7E0106)
    local s0150 = get_u16(0x7E0150)
    print(string.format("[vuelca_rejilla] f2400 $D4=%d $D2=%d $0106=$%04X $0150=$%04X", d4, d2, s0106, s0150))
    log(string.format("f2400 $D4=%d $D2=%d $0106=$%04X $0150=$%04X\n", d4, d2, s0106, s0150))
  end

  -- Verificar el clasificador en vivo: x16/y16 -> indice -> valor rejilla
  if frames >= 2400 and frames <= 2600 and log_file then
    local y16 = get_u16(0x7E142F)
    local x16 = get_u16(0x7E142B)
    local z = get_u8(0x7E1433)
    local idx = -1
    local gval = -1
    if y16 < 0x200 and x16 < 0x200 then
      local a = (y16 & 0x1F8) * 8
      local b = (x16 & 0x1F8) / 8
      idx = a + b
      gval = get_u8(0x7E9000 + idx)
    end
    log(string.format("%d,%d,%d,%d,z=%d,idx=%d,g=%d,d4=%d\n",
      frames, x16, y16, z, z, idx, gval, get_u8(0x7E00D4)))
  end

  -- Segundo volcado a mitad de partido para comprobar que no cambia
  if frames == 8000 then
    volcar_rejilla("f8000")
  end

  if frames >= 8100 and not cierres_done then
    if rej_file then rej_file:close() rej_file = nil end
    if log_file then log_file:flush() log_file:close() log_file = nil end
    print(string.format("[vuelca_rejilla] COMPLETADO en frame %d", frames))
    cierres_done = true
  end
end

emu.addEventCallback(on_frame, emu.eventType.endFrame)
