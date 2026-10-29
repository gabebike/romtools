-- estado_ppu.lua - VOLCADO DEL ESTADO COMPLETO DEL PPU EN FRAMES DE PARTIDO.
--
-- Por que existe: en el partido la pelota y su sombra NO aparecen en la OAM
-- (medido: 1200 frames de fisica con OAM completa; en el frame 2749 la pelota
-- esta en pantalla en (80,135) y no hay ningun sprite ahi).  Antes de seguir
-- hay que saber con que capa se dibujan: este script vuelca emu.getState()
-- entero (aplanado) en varios frames y ademas la tabla de tilemap de cada
-- capa y los registros de mode7.
--
-- SALIDA:
--   estado_f<NNNNN>.txt  claves y valores del estado (aplanado)
--   listo.txt
--
-- ARRANQUE:
--   Mesen.exe --testrunner estado_ppu.lua "smash.sfc" --timeout=600

local carpeta = emu.getScriptDataFolder()
local frames = 0
local adaptado = false
local adaptas = 0
local ventana_adapta = nil
local capturando = false
local capturados = 0
local objetivos = { [2740] = true, [2741] = true, [2750] = true, [2760] = true }

local pulsaciones = {
  { 700, 720, "start", "titulo -> menu" },
  { 950, 970, "start", "Exhibition" },
  { 1150, 1165, "down", "GAME SELECT: bajar 1" },
  { 1180, 1195, "down", "GAME SELECT: bajar 2 -> Com vs Com" },
}

local function escribir(nombre, texto, modo)
  local h = io.open(carpeta .. "/" .. nombre, modo or "w")
  if h then h:write(texto); h:close(); return true end
  return false
end

local function ap(s)
  escribir("diario.txt", s .. "\n", "a")
  print(s)
end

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
  if adaptado or frames < 1250 or frames > 7050 then return end
  if (frames - 1250) % 150 ~= 0 then return end
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" then return end
  local tam = #png
  if tam >= 20000 and adaptas < 12 then
    adaptas = adaptas + 1
    ventana_adapta = { frames + 1, frames + 21 }
  elseif tam >= 3000 then
    adaptado = true
    ventana_adapta = nil
    ap("adaptativo: pantalla de juego -> esperando frames objetivo")
  end
end

local function aplana(t, prefijo, salida)
  for k, v in pairs(t) do
    local clave = (prefijo == "" and "" or prefijo .. ".") .. tostring(k)
    if type(v) == "table" then
      aplana(v, clave, salida)
    else
      salida[#salida + 1] = clave .. " = " .. tostring(v)
    end
  end
end

local function volcar(f)
  local st = emu.getState()
  local salida = {}
  aplana(st, "", salida)
  table.sort(salida)
  escribir(string.format("estado_f%05d.txt", f), table.concat(salida, "\n") .. "\n")
  ap(string.format("volcado estado frame %d (%d claves)", f, #salida))

  -- registros PPU crudos que interesan para capas y mode7
  -- (0x2105 = BGMODE, 0x212C = TM/TS, 0x2133 = SETINI, 0x211B..0x2120 = M7)
  local regs = { 0x2105, 0x212C, 0x212D, 0x2133, 0x211B, 0x211C, 0x211D,
    0x211E, 0x211F, 0x2120, 0x2107, 0x2108, 0x2109, 0x210A, 0x210B,
    0x2123, 0x2124, 0x2125, 0x2130, 0x2131, 0x2115, 0x2116, 0x2117 }
  local h = {}
  for _, a in ipairs(regs) do
    h[#h + 1] = string.format("$%04X = $%02X (%d)", a,
      emu.read(a, emu.memType.snesMemory), emu.read(a, emu.memType.snesMemory))
  end
  escribir(string.format("regs_f%05d.txt", f), table.concat(h, "\n") .. "\n")
end

local function por_frame()
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0
  adaptativo()
  if adaptado and objetivos[f] and not capturando then
    capturando = true
    volcar(f)
    capturando = false
    capturados = capturados + 1
    if capturados >= 4 then
      escribir("listo.txt", "estado_ppu completo\n")
      return false
    end
  end
  return false
end

emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)
emu.addEventCallback(por_frame, emu.eventType.endFrame)
