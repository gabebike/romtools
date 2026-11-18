-- spc_recon.lua - QUE NOMBRES TIENE EL ESTADO Y LAS MEMORIAS DE LA APU.
--
-- POR QUE ESTE SCRIPT
-- ===================
-- Para ripear el audio del ROM sin depender de herramientas de terceros hace
-- falta un fichero .spc por cancion, y ese fichero necesita cosas que son del
-- SPC700 (la APU del SNES):
--
--   * los 64 KB de RAM de la APU      -> emu.memType.spcRam
--   * los 128 registros del DSP       -> emu.memType.spcDspRegisters
--   * los registros del CPU de la APU -> PC, A, X, Y, PSW, SP
--
-- Los dos primeros son MEMORIA y se leen con emu.read. Los ultimos NO son
-- memoria, y no aparecen en la lista de funciones de la API Lua (estan medidas,
-- no supuestas: son las 52 de Core/Debugger/LuaApi.cpp). Pero emu.getState()
-- serializa el ESTADO ENTERO de la consola como una tabla con nombres, y ahi
-- tienen que estar.
--
-- COMO SE DESCUBREN (NO SE SUPONEN)
-- ================================
-- Este script NO asume ni un nombre: vuelca a un fichero TODAS las claves de
-- emu.getState(), TODOS los tipos de emu.eventType y TODOS los tamanos de
-- emu.memType. Con eso se escribe el extractor de verdad sin adivinar nada.
--
-- SE VUELCA AL CARGAR, NO EN UN EVENTO
-- ====================================
-- La version anterior se esperaba a un evento de emu.eventType y no escribio
-- nada: en modo consola puede que no llegue ninguno. Aqui se vuelca todo en el
-- propio momento de la carga, que es cuando el script se ejecuta una vez.
-- Todo va envuelto en pcall: si algo falla, queda escrito QUE fallo.
--
-- SALIDA (R:\Documents\Mesen2\LuaScriptData\spc_recon\spc_recon.txt)
--
-- ARRANQUE (ojo: si Mesen2 ya esta abierto, el segundo proceso se lo pasa al
-- primero y NO arranca en modo consola; hay que cerrarlo antes):
--
--   Mesen.exe --testrunner spc_recon.lua "smash.sfc" --timeout=8

local carpeta = emu.getScriptDataFolder()
local h = io.open(carpeta .. "/spc_recon.txt", "w")

local function w(s)
  if h then h:write(s .. "\n") end
  print(s)
end

w("cargado ok, carpeta = " .. carpeta)

w("")
w("=== emu.eventType ===")
if emu.eventType then
  local ks = {}
  for k in pairs(emu.eventType) do table.insert(ks, k) end
  table.sort(ks)
  for _, k in ipairs(ks) do
    w("  " .. k .. " = " .. tostring(emu.eventType[k]))
  end
else
  w("  (sin emu.eventType)")
end

w("")
w("=== emu.getState() ===")
local ok, res = pcall(emu.getState)
if ok and type(res) == "table" then
  local ks = {}
  for k in pairs(res) do table.insert(ks, k) end
  table.sort(ks)
  w("claves: " .. #ks)
  for _, k in ipairs(ks) do
    w("  " .. k .. " = " .. tostring(res[k]))
  end
else
  w("getState fallo: " .. tostring(res))
end

w("")
w("=== emu.memType con tamano > 0 ===")
local nombres = {}
for k in pairs(emu.memType) do table.insert(nombres, k) end
table.sort(nombres)
for _, k in ipairs(nombres) do
  local ok2, sz = pcall(emu.getMemorySize, emu.memType[k])
  if ok2 then
    if sz > 0 then w("  " .. k .. " = " .. sz .. " bytes") end
  else
    w("  " .. k .. " = ERROR " .. tostring(sz))
  end
end

w("")
w("fin del volcado")
if h then h:close() end
