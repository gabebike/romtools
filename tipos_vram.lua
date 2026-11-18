-- tipos_vram.lua - CUAL DE LOS CUATRO TIPOS DE 65536 ES LA VRAM DE VERDAD.
--
-- POR QUE EXISTE
-- =============
-- emu.getMemorySize devuelve 65536 para CUATRO tipos (1, 17, 20 y 21;
-- HALLAZGOS 12.2), y anim_jug.lua se quedo con el PRIMERO (el 1).  Con ese
-- volcado la reconstruccion de los sprites salia ruido (1,97 % contra la
-- captura; con la VRAM de Example, tipo 17, daba 100,000 %).  Aqui se
-- vuelcan los cuatro en el MISMO frame y se cuentan los bytes que difieren
-- entre ellos, asi no se supone nada.
--
-- SALIDA (R:\Documents\Mesen2\LuaScriptData\tipos_vram\)
--   v1.bin v17.bin v20.bin v21.bin   65536 bytes cada uno
--   cgram.bin oam.bin                para cotejo
--   cap.png                          captura del frame
--   diario.txt                       diferencias contadas
--
-- ARRANQUE:
--   Mesen.exe --testrunner tipos_vram.lua "smash.sfc" --timeout=40

local carpeta = emu.getScriptDataFolder()
local TIPOS = { 1, 17, 20, 21 }
local F_DUMP = 500          -- el logotitulo ya esta cargado a partir de ~300
local F_FIN = F_DUMP + 5
local frames = 0
local hecho = false

local function guardar(nombre, cuerpo)
  local h = io.open(carpeta .. "/" .. nombre, "wb")
  if h then h:write(cuerpo); h:close(); return true end
  return false
end

local function ap(s)
  local h = io.open(carpeta .. "/diario.txt", "a")
  if h then h:write(s .. "\n"); h:close() end
  print(s)
end

local function lee(dir, n, t)
  local partes = {}
  local actual = dir
  local pendiente = n
  while pendiente > 0 do
    local trozo = math.min(pendiente, 256)
    local args = {}
    for i = 1, trozo do
      args[i] = emu.read(actual + i - 1, t)
    end
    partes[#partes + 1] = string.char(table.unpack(args))
    actual = actual + trozo
    pendiente = pendiente - trozo
  end
  return table.concat(partes)
end

local function por_frame()
  frames = frames + 1
  if not hecho and frames >= F_DUMP then
    hecho = true
    local vols = {}
    for _, t in ipairs(TIPOS) do
      vols[t] = lee(0, 65536, t)
      guardar("v" .. t .. ".bin", vols[t])
    end
    local ok, png = pcall(function() return emu.takeScreenshot() end)
    if ok and type(png) == "string" then guardar("cap.png", png) end
    guardar("cgram.bin", lee(0, 512, 19))
    guardar("oam.bin", lee(0, 544, 18))
    ap(string.format("volcados en frame %d", frames))
    for i = 1, #TIPOS do
      for j = i + 1, #TIPOS do
        local a, b = vols[TIPOS[i]], vols[TIPOS[j]]
        local dif, dif_obj = 0, 0
        for k = 1, 65536 do
          if a:byte(k) ~= b:byte(k) then
            dif = dif + 1
            if k > 32768 then dif_obj = dif_obj + 1 end
          end
        end
        ap(string.format("  tipo %d vs tipo %d: %d/65536 distintos (region 0x8000+: %d/32768)",
          TIPOS[i], TIPOS[j], dif, dif_obj))
      end
    end
  end
  if frames >= F_FIN then
    ap("listo")
    return false
  end
  return false
end

emu.addEventCallback(por_frame, emu.eventType.endFrame)
