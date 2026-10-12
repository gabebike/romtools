-- tipos_memoria.lua - QUE ES CADA NUMERO DE TIPO DE emu.read()
--
-- Los tipos de memoria de Mesen2 no estan en la documentacion disponible:
-- spc_pistas.lua los descubrio SOLO POR EL TAMANO (544=OAM, 512=CGRAM,
-- 65536=VRAM, HALLAZGOS 8.9).  Eso deja una duda honesta: que un tipo
-- devuelva 512 bytes no prueba que sea la CGRAM.
--
-- Este script enumera los tipos 0..31 y, para cada uno, deja ver:
--   * nombre (si Mesen lo expone)
--   * tamano
--   * los primeros bytes, para ver si parecen lo que dicen ser
--
-- Sale en ~2 s y NO depende de ninguna pantalla: se puede correr en la
-- pantalla de titulo.
--
-- ARRANQUE:
--   Mesen.exe --testrunner tipos_memoria.lua "smash.sfc" --timeout=20

local carpeta = emu.getScriptDataFolder()
local lineas = {}

local function ap(s)
  lineas[#lineas + 1] = s
  print(s)
end

ap("=== tipos de memoria de emu.read() (0..31) ===")
ap("tamano  tipo  primeros bytes")

for t = 0, 31 do
  local ok, n = pcall(emu.getMemorySize, t)
  if ok and type(n) == "number" then
    local trozo = math.min(n, 16)
    local bytes = {}
    local okr = true
    for i = 0, trozo - 1 do
      local ok2, v = pcall(emu.read, i, t)
      if ok2 and type(v) == "number" then
        bytes[#bytes + 1] = string.format("%02X", v % 256)
      else
        okr = false
        break
      end
    end
    ap(string.format("%6d  %4d  %s", n, t,
      okr and table.concat(bytes, " ") or "(no se puede leer)"))
  else
    ap(string.format("  ----  %4d  (sin getMemorySize)", t))
  end
end

local h = io.open(carpeta .. "/tipos.txt", "w")
if h then
  h:write(table.concat(lineas, "\n"))
  h:write("\n")
  h:close()
end
