-- spc_prueba.lua - QUE CALLBACKS LLEGAN EN MODO CONSOLA.
--
-- spc_saca.lua no escribio nada: dependia de emu.eventType.endFrame y en modo
-- consola puede que los eventos no se disparen. Este script comprueba QUE llega
-- de verdad, sin suponerlo: registra un callback de evento y otro de memoria y
-- va apuntando en un fichero lo que llegue, ademas del enum emu.callbackType,
-- que es el que hace falta para el de memoria.
--
-- ARRANQUE:
--   Mesen.exe --testrunner spc_prueba.lua "smash.sfc" --timeout=25

local carpeta = emu.getScriptDataFolder()
local fichero = carpeta .. "/prueba.txt"

local function ap(s)
  local h = io.open(fichero, "a")
  if h then h:write(s .. "\n"); h:close() end
  print(s)
end

local h = io.open(fichero, "w")
if h then h:write("empezado\n"); h:close() end
print("spc_prueba: cargado")

-- enums que hacen falta
if emu.callbackType then
  local ks = {}
  for k in pairs(emu.callbackType) do table.insert(ks, k) end
  table.sort(ks)
  for _, k in ipairs(ks) do ap("callbackType." .. k .. " = " .. tostring(emu.callbackType[k])) end
else
  ap("sin emu.callbackType")
end
if emu.cpuType then
  local ks = {}
  for k in pairs(emu.cpuType) do table.insert(ks, k) end
  table.sort(ks)
  for _, k in ipairs(ks) do ap("cpuType." .. k .. " = " .. tostring(emu.cpuType[k])) end
else
  ap("sin emu.cpuType")
end

local frames = 0
local accs = 0

local function por_frame()
  frames = frames + 1
  if frames == 1 then ap("EVENTO endFrame llega (1)") end
  if frames % 120 == 0 then ap("EVENTO endFrame frames=" .. frames) end
end

local function por_acceso(dir, val, tipo)
  accs = accs + 1
  if accs == 1 then ap("MEMORIA llega (1), dir=" .. tostring(dir)) end
  if accs % 200000 == 0 then ap("MEMORIA accesos=" .. accs) end
end

local ok1, e1 = pcall(emu.addEventCallback, por_frame, emu.eventType.endFrame)
ap("addEventCallback(fn, endFrame) -> " .. tostring(ok1) .. " " .. tostring(e1))

if emu.callbackType then
  -- el orden de los argumentos NO es el del C++: se leen del final de la pila,
  -- o sea que en Lua la funcion va PRIMERO y los parametros despues, al reves.
  local ok2, e2 = pcall(emu.addMemoryCallback, por_acceso, emu.callbackType.exec,
      0x0000, 0xFFFF, emu.cpuType.snes, emu.memType.snesMemory)
  ap("addMemoryCallback(fn, exec, 0, FFFF, snes, snesMemory) -> " .. tostring(ok2) .. " " .. tostring(e2))
end

ap("registrado; ahora a esperar")
