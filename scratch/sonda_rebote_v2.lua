-- sonda_rebote_v2.lua - TRAZA EXACTA DEL REBOTE VERTICAL.
--
-- Objetivo: cerrar los 76 contactos sin clasificar y los 7 "+1 subpx" de
-- §43.2.  Ademas del estado por frame, engancha callbacks en la rutina
-- $01:9356..$940D para volcar, en el momento exacto:
--   * $1426/$1427/$1428 antes de negar,
--   * $D2, $D4, $0168, $14C2, $014E, $0126, $0128, $012A, $0174,
--   * el producto de $808B65 ($34/$35/$36) y el resultado final,
--   * la gravedad derivada que se escribe en $0126.
--
-- ARRANQUE:
--   Mesen.exe --testrunner romtools/scratch/sonda_rebote_v2.lua "<rom>" --timeout=1500

local carpeta = emu.getScriptDataFolder()
local frames = 0
local capturando = false
local terminado = false
local adaptas = 0
local adaptado = false
local ventana_adapta = nil

local FRAME_FIN = 32000
local FRAME_LOG_DESDE = 2000

local function escribir(nombre, texto, modo)
  local h = io.open(carpeta .. "/" .. nombre, modo or "w")
  if h then h:write(texto); h:close(); return true end
  return false
end

local function ap(s)
  escribir("diario.txt", s .. "\n", "a")
  print(s)
end

local function u8(dir)
  return emu.read(dir, emu.memType.snesWorkRam)
end

local function u16(dir)
  return u8(dir) | (u8(dir + 1) << 8)
end

local function s16(dir)
  local v = u16(dir)
  if v >= 0x8000 then v = v - 0x10000 end
  return v
end

-- navegacion medida (traza_outs2 / sonda_b553)
local pulsaciones = {
  { 700, 720, "start", "titulo -> menu" },
  { 950, 970, "start", "Exhibition" },
  { 1150, 1165, "down", "GAME SELECT: bajar 1" },
  { 1180, 1195, "down", "GAME SELECT: bajar 2 -> Com vs Com" },
}
local ADAPTA_DESDE, ADAPTA_HASTA, ADAPTA_PASO = 1250, 7050, 150
local ADAPTA_TOPE = 12

local function en_encuesta()
  for _, p in ipairs(pulsaciones) do
    if frames >= p[1] and frames <= p[2] then
      pcall(function() emu.setInput({ [p[3]] = true }, 0) end)
      return
    end
  end
  if ventana_adapta and frames >= ventana_adapta[1] and frames <= ventana_adapta[2] then
    pcall(function() emu.setInput({ ["start"] = true }, 0) end)
    return
  end
  pcall(function() emu.setInput({}, 0) end)
end

local function adaptativo()
  if adaptado or capturando or frames < ADAPTA_DESDE or frames > ADAPTA_HASTA then return end
  if (frames - ADAPTA_DESDE) % ADAPTA_PASO ~= 0 then return end
  local f = tonumber(emu.getState()["frameCount"]) or 0
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" then return end
  local tam = #png
  if tam >= 20000 and adaptas < ADAPTA_TOPE then
    adaptas = adaptas + 1
    ventana_adapta = { frames + 1, frames + 21 }
  elseif tam >= 3000 then
    adaptado = true
    ventana_adapta = nil
    capturando = true
    ap("CAPTURA desde frame=" .. f)
  end
end

local function estado_compacto()
  local st = emu.getState()
  local f = tonumber(st["frameCount"]) or 0
  return string.format(
    "f=%d bz=%d bzf=%d bzh=%d bx=%d by=%d vx=%d vp=%d vz=%d"
    .. " g126=%d g128=%d g12a=%d d2=%d d4=%d coef=%d c14c2=%d"
    .. " vzl=%d vzh=%d vzs=%d"
    .. " s1402=%d c14e=%d c148=%d c14a=%d c14c=%d c150=%d"
    .. " p1470=%d p1472=%d p1476=%d"
    .. " s130=%d s132=%d s180=%d s182=%d"
    .. " p1st=%d p1x=%d p1z=%d p2st=%d p2x=%d p2z=%d"
    .. " id=%d idprev=%d",
    f, u16(0x1432), u8(0x1432), u8(0x1433), u16(0x142A), u16(0x142E),
    s16(0x141E), s16(0x1422), s16(0x1426),
    u16(0x0126), u8(0x0128), u8(0x012A), u16(0x00D2), u16(0x00D4),
    u16(0x0168), u16(0x14C2), u8(0x1426), u8(0x1427), u8(0x1428),
    u16(0x1402), u16(0x014E), u16(0x0148), u16(0x014A), u16(0x014C), u16(0x0150),
    u16(0x1470), u16(0x1472), u16(0x1476),
    u16(0x0130), u16(0x0132), u16(0x0180), u16(0x0182),
    u16(0x1002), u16(0x102B), u16(0x102F), u16(0x1102), u16(0x112B), u16(0x112F),
    u16(0x14B8), u16(0x14BA))
end

local function log_estado()
  if frames >= FRAME_LOG_DESDE and not terminado then
    escribir("estado.log", estado_compacto() .. "\n", "a")
  end
end

local function f_actual()
  local st = emu.getState()
  return tonumber(st["frameCount"]) or frames
end

-- $01937A: entrada del rebote, antes de negar $1426.
local function cb_entrada(addr, value, flags)
  local f = f_actual()
  escribir("botes.log", string.format(
    "ENT f=%d vz=%d vzl=%d vzh=%d d2=%d d4=%d coef=%d c14c2=%d"
    .. " c14e=%d g126=%d g128=%d g12a=%d v174=%d d0=%d\n",
    f, s16(0x1426), u8(0x1426), u8(0x1427), u16(0x00D2), u16(0x00D4),
    u16(0x0168), u16(0x14C2), u16(0x014E),
    u16(0x0126), u8(0x0128), u8(0x012A), u16(0x0174), u16(0x00D0)), "a")
end

-- $0193AF: justo despues de JSL $808B65; $35 es el byte medio del producto.
local function cb_producto(addr, value, flags)
  local f = f_actual()
  escribir("botes.log", string.format(
    "MUL f=%d p34=%d p35=%d p36=%d vzneg=%d\n",
    f, u16(0x0034), u8(0x0035), u8(0x0036), s16(0x1426)), "a")
end

-- $0193B4: despues de STA $1426; ya esta el resultado vertical.
local function cb_resultado(addr, value, flags)
  local f = f_actual()
  escribir("botes.log", string.format(
    "RES f=%d vz=%d d2=%d d4=%d\n",
    f, s16(0x1426), u16(0x00D2), u16(0x00D4)), "a")
end

-- $0193C6: antes de LSR x4; $35 es el producto de $E0 * vz_out.
local function cb_grav(addr, value, flags)
  local f = f_actual()
  escribir("botes.log", string.format(
    "GRA f=%d p34=%d p35=%d p36=%d g126=%d\n",
    f, u16(0x0034), u8(0x0035), u8(0x0036), u16(0x0126)), "a")
end

-- $0193CF: despues de STA $0126 (nueva gravedad derivada).
local function cb_grav_fin(addr, value, flags)
  local f = f_actual()
  escribir("botes.log", string.format(
    "GRF f=%d g126=%d d2=%d d4=%d\n",
    f, u16(0x0126), u16(0x00D2), u16(0x00D4)), "a")
end

-- $0193E5: despues de INC $D2; estado final del contacto.
local function cb_fin(addr, value, flags)
  local f = f_actual()
  escribir("botes.log", string.format(
    "FIN f=%d d2=%d d4=%d vz=%d vx=%d vp=%d c14e=%d\n",
    f, u16(0x00D2), u16(0x00D4), s16(0x1426), s16(0x141E), s16(0x1422),
    u16(0x014E)), "a")
end

local function cb_coef(addr, value, flags)
  local f = f_actual()
  escribir("coef.log", string.format("COEF f=%d dir=%04X val=%04X\n",
    f, addr, value & 0xFFFF), "a")
end

local function tick()
  if terminado then return false end
  frames = frames + 1
  en_encuesta()
  adaptativo()
  if capturando then log_estado() end
  if frames >= FRAME_FIN then
    terminado = true
    escribir("listo.txt", "fin frame=" .. frames .. "\n")
    ap("FIN frame=" .. frames)
    return false
  end
  return false
end

escribir("arrancado.txt", "sonda_rebote_v2.lua\n")
escribir("botes.log", "# eventos de rebote\n")
escribir("coef.log", "# escrituras a $0168\n")
escribir("estado.log", "# estado por frame\n")

-- La ROM es LoROM y el codigo de la pelota se ejecuta a traves del espejo
-- $81 (igual que $81B553 en sonda_b553.lua), no de $01.  Se enganchan las
-- dos mitades por si alguna llamada usa el banco bajo.
local ganchos = {
  { cb_entrada,  0x937A, "entrada" },
  { cb_producto, 0x93AF, "producto" },
  { cb_resultado, 0x93B4, "resultado" },
  { cb_grav,     0x93C6, "gravedad" },
  { cb_grav_fin, 0x93CF, "gravedad_fin" },
  { cb_fin,      0x93E5, "fin" },
}
for _, g in ipairs(ganchos) do
  for _, banco in ipairs({ 0x81, 0x01 }) do
    local dir = (banco << 16) | g[2]
    local ok, err = pcall(function()
      emu.addMemoryCallback(g[1], emu.callbackType.exec, dir, dir,
        emu.cpuType.snes, emu.memType.snesMemory)
    end)
    if not ok then ap(string.format("ERROR callback %s %06X: %s",
      g[3], dir, tostring(err))) end
  end
end
local okc, errc = pcall(function()
  emu.addMemoryCallback(cb_coef, emu.callbackType.write, 0x0168, 0x0168,
    emu.cpuType.snes, emu.memType.snesWorkRam)
end)
if not okc then ap("ERROR callback coef: " .. tostring(errc)) end

emu.addEventCallback(tick, emu.eventType.endFrame)
