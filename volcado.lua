-- volcado.lua - OAM + VRAM + CGRAM DE SNES, FRAME A FRAME.
--
-- POR QUE ESTE SCRIPT
-- ==================
-- Las cosas que faltan por medir en el ROM (tramado de la pista azul, VRAM de
-- esa pista y paletas de los 20 personajes) NO se pueden sacar de las
-- capturas: hacen falta los registros crudos del PPU tal cual los ve el juego.
-- Eso solo lo da el emulador, y solo con un script cargado a mano en Mesen2,
-- porque Mesen2 no arranca scripts solos.
--
-- DEL QUE EXISTIA, SOLO SOBREVIVE arranque.lua; este lo reescribe entero.
--
-- COMO SE DESCUBREN LOS TIPOS DE MEMORIA (NO SE SUPONEN)
-- =====================================================
-- emu.read(dir, tipo) necesita el numero de tipo, y esos numeros NO estan en
-- la documentacion disponible aqui: son los del enum SnesCgRam/SnesVideoRam/
-- SnesSpriteRam/... de MesenCore.dll. Los nombres si estan medidos (busqueda
-- de literales en el binario: la tabla de enums los trae todos seguidos), pero
-- los VALORES se encuentran aqui MIDIENDO: emu.getMemorySize(t) para
-- t = 0..511, y el que de 544 es el OAM (128 objetos de 4 bytes + los 32 del
-- modo direct), el que de 512 la CGRAM (256 colores de 16 bits), el de 65536
-- la VRAM y el de 131072 la WRAM. Son tamaños que solo puede tener la SNES, asi
-- que no hay forma de confundirlos. Todo lo que salga se escribe en
-- cabecera.txt, tambien los tamaños que sobran, para poder revisarlo sin
-- volver a ejecutar nada.
--
-- Si no se encontrara ninguno (cambio de version de Mesen2), el script se para
-- y lo dice: NO se sustituyen los numeros por otros inventados.
--
-- LIMITES QUE MANDAN
-- ==================
--   * Un segundo de CPU por callback (lo advierte la propia ayuda de Mesen2).
--     Por eso el fichero se abre y se cierra CADA frame, como arranque.lua: un
--     descriptor abierto entre callbacks puede quedar mal si se recarga.
--   * Por eso NO se vuelve a leer la VRAM entera cada frame: serian 65536
--     lecturas. Se lee un trozo de TROZO = 4096 bytes por frame, y con 16
--     frames se tiene la VRAM COMPLETA. Se va en serie continua (31 series por
--     cada 500 frames), cada una con su frame de inicio, asi que despues se
--     puede elegir la de la referencia sin adivinar nada.
--   * OAM (544) + CGRAM (512) = 1056 lecturas por frame: si caben, caben.
--
-- LA SERIE NO EMPIEZA EN EL FRAME 1 A SECAS
-- ==========================================
-- Las 16 lecturas de un trozo pueden caer en la pantalla de arranque, que no
-- tiene nada que ver con la pista. Por eso cada linea lleva el vscroll del
-- modo 7 (pan = 128 - vscroll, la ley medida con R2 = 0,9667): con el se sabe
-- en que frame esta la camara en reposo en la posicion de referencia, y la
-- serie de VRAM que encaje con esa es la de la pista.
--
-- SALIDA (R:\Documents\Mesen2\LuaScriptData\volcado\)
-- ===================================================
--   cabecera.txt     los tipos descubiertos y sus tamaños
--   volcado.txt      una linea por frame con vscroll y los cambios
--   vram_f0400.bin   65536 bytes: VRAM de la serie iniciada en el frame 400
--                    (y vram_f0416.bin, vram_f0432.bin, ... en serie)
--   cgram.bin        512 bytes (la última)
--   oam.bin          544 bytes (la última)
--   oam_log.bin      por cada frame con cambios: <u32 little-endian><544 bytes>
--   pantalla_400.png la captura del frame 400 (256x224), si takeScreenshot la
--                    deja en la carpeta del script
--   listo.txt        aparece al terminar los MAX frames
--   arrancado.txt    aparece en cuanto se carga (si no hay Play, no pasa nada)
--
-- COMO SE CARGA (a mano, siempre)
-- ===============================
--   Mesen2 -> Debugger -> Scripting -> Load... -> volcado.lua -> Play.
--   Se para solo al llegar a MAX frames (escribe listo.txt). OJO: si se cambia
--   de ROM o se reinicia el emulador, hay que volver a darle a Play.

local carpeta = emu.getScriptDataFolder()
local MAX = 500          -- frames que se vuelcan
local FOTO = 400         -- frame en que se guarda la captura
local TROZO = 4096       -- bytes de VRAM por frame (limitado por el segundo)
local VS_REF = 128       -- vscroll de la camara en reposo en la referencia

-- tamaños con los que se IDENTIFICA cada región (medidos, SNES)
local ESPERA = { OAM = 544, CGRAM = 512, VRAM = 65536, WRAM = 131072 }

-- números de la versión anterior, solo para mostrarlos si la busqueda falla;
-- NO se usan como sustituto: si no hay medidas, el script se para.
local RESERVA = { OAM = 18, CGRAM = 19, VRAM = 17, WRAM = 15 }

local frames = 0
local tipo = {}          -- tipo.OAM, tipo.CGRAM, tipo.VRAM (enteros)
local prev_oam, prev_cgram
local vram_buf = ""      -- serie de VRAM en curso
local vram_inicio = 0    -- frame en que empezo esa serie
local vram_series = 0    -- series completadas
local terminado = false  -- corte explícito: no se fia del valor de retorno

local function escribir(nombre, texto, modo)
  local h = io.open(carpeta .. "/" .. nombre, modo or "w")
  if h then
    h:write(texto)
    h:close()
    return true
  end
  return false
end

local function nota(s)
  escribir("volcado.txt", s, "a")
end

------------------------------------------------------------------------
-- 1) buscar los tipos por su tamaño
------------------------------------------------------------------------
local function descubrir()
  local por_tam = {}       -- por_tam[n] = { t1, t2, ... }
  for t = 0, 511 do
    local ok, n = pcall(emu.getMemorySize, t)
    if ok and type(n) == "number" and n > 0 then
      if not por_tam[n] then por_tam[n] = {} end
      table.insert(por_tam[n], t)
    end
  end

  local h = "# volcado.lua: tipos de memoria descubiertos con emu.getMemorySize\n"
  local hay = false
  for _, nombre in ipairs({ "OAM", "CGRAM", "VRAM", "WRAM" }) do
    local tam = ESPERA[nombre]
    local cands = por_tam[tam]
    if cands and #cands > 0 then
      tipo[nombre] = cands[1]
      hay = true
      h = h .. string.format(
        "  %-6s tamano=%6d  tipo=%d  (con ese mismo tamaño también: %s)\n",
        nombre, tam, cands[1],
        #cands > 1 and table.concat(cands, ", ") or "nadie más")
    else
      h = h .. string.format(
        "  %-6s tamano=%6d  NO ENCONTRADO entre los tipos 0..511\n",
        nombre, tam)
    end
  end

  -- todos los tamaños que devolvió el emulador, para poder revisarlo a mano
  h = h .. "\n# todos los tamaños vistos (tamaño: tipos):\n"
  local claves = {}
  for tam in pairs(por_tam) do table.insert(claves, tam) end
  table.sort(claves)
  for _, tam in ipairs(claves) do
    h = h .. string.format("  %7d: %s\n", tam, table.concat(por_tam[tam], ", "))
  end

  if not hay then
    h = h .. "\n# NO SE HA ENCONTRADO NINGUNO: revisar los tipos de esta versión.\n"
    h = h .. "# números de la versión anterior (SIN VERIFICAR AQUÍ, solo informativos):\n"
    for _, nombre in ipairs({ "OAM", "CGRAM", "VRAM", "WRAM" }) do
      h = h .. string.format("  %-6s %d\n", nombre, RESERVA[nombre])
    end
  end

  escribir("cabecera.txt", h)
  return hay
end

------------------------------------------------------------------------
-- 2) leer y convertir a bytes
------------------------------------------------------------------------
local function leer(dir, t, n)
  local r = {}
  for i = 0, n - 1 do
    r[i + 1] = emu.read(dir + i, t)
  end
  return r
end

-- string.char no admite 4096 argumentos seguidos (se pasa de la pila), asi
-- que se arma por bloques de 256.
local function a_bytes(t)
  local partes = {}
  for i = 1, #t, 256 do
    local bloque = {}
    for j = i, math.min(i + 255, #t) do
      bloque[#bloque + 1] = t[j]
    end
    partes[#partes + 1] = string.char(table.unpack(bloque))
  end
  return table.concat(partes)
end

-- -> lista de { offset, valor } de los bytes que cambian (nil = todos)
local function cambia(prev, act)
  local d = {}
  for i = 1, #act do
    if prev[i] ~= act[i] then
      d[#d + 1] = { i - 1, act[i] }
    end
  end
  return d
end

local function log_binario(nombre, cabecera, cuerpo)
  local h = io.open(carpeta .. "/" .. nombre, "ab")
  if h then
    if cabecera then h:write(cabecera) end
    h:write(cuerpo)
    h:close()
    return true
  end
  return false
end

local function guardar(nombre, cuerpo)
  local h = io.open(carpeta .. "/" .. nombre, "wb")
  if h then
    h:write(cuerpo)
    h:close()
    return true
  end
  return false
end

------------------------------------------------------------------------
-- 3) el callback de frame
------------------------------------------------------------------------
local function por_frame()
  if terminado then return false end
  frames = frames + 1

  if frames == 1 then
    if not descubrir() then
      terminado = true
      escribir("volcado.txt",
        "SE PARA: no se han encontrado los tipos de memoria.\n" ..
        "Mirar cabecera.txt y actualizar ESPERA/RESERVA segun esta version.\n")
      return false
    end
    escribir("volcado.txt",
      "VOLCADO OAM+VRAM+CGRAM  (volcado.lua)\n" ..
      "# F0042 vs=128 oam=12 cgram=0 vram=4096  |  o:$0003=17 c:$0010=31\n" ..
      "#   vs      = ppu.mode7.vscroll (pan = 128 - vs, ley con R2 = 0,9667)\n" ..
      "#   oam=    = bytes del OAM que cambian en este frame (INI = el primero)\n" ..
      "#   cgram=  = bytes de la paleta que cambian\n" ..
      "#   vram=   = bytes de VRAM leidos en este frame (4096 x 16 = una serie)\n" ..
      "#   o:$0003=17 dentro del OAM, byte 3 vale 17 (decimal)\n" ..
      "#   c:$0010=31 dentro de la CGRAM\n\n")
    nota(string.format("cabecera: OAM=%d CGRAM=%d VRAM=%d WRAM=%d\n\n",
      tipo.OAM, tipo.CGRAM, tipo.VRAM, tipo.WRAM))
  end

  local s = emu.getState()
  local vs = s["ppu.mode7.vscroll"]

  ---------------------------------------------------------------- VRAM
  -- serie continua: 4096 por frame, y cada 16 se guarda completa con el
  -- frame de inicio, para poder escoger despues la de la referencia.
  if #vram_buf == 0 then vram_inicio = frames end
  local bloque = leer(#vram_buf, tipo.VRAM, TROZO)
  vram_buf = vram_buf .. a_bytes(bloque)
  local vram_este = TROZO
  if #vram_buf >= ESPERA.VRAM then
    local nombre = string.format("vram_f%04d.bin", vram_inicio)
    if guardar(nombre, vram_buf) then
      vram_series = vram_series + 1
      nota(string.format("# SERIE DE VRAM COMPLETA: %s (frames %d..%d)\n",
        nombre, vram_inicio, frames))
    end
    vram_buf = ""
  end

  ---------------------------------------------------------------- CGRAM
  local cgram = leer(0, tipo.CGRAM, ESPERA.CGRAM)
  local dc = nil
  if prev_cgram ~= nil then dc = cambia(prev_cgram, cgram) end
  if prev_cgram == nil or #dc > 0 then
    guardar("cgram.bin", a_bytes(cgram))
  end

  ---------------------------------------------------------------- OAM
  local oam = leer(0, tipo.OAM, ESPERA.OAM)
  local dO = nil
  if prev_oam ~= nil then dO = cambia(prev_oam, oam) end
  if prev_oam == nil or #dO > 0 then
    guardar("oam.bin", a_bytes(oam))
    if dO and #dO > 0 then
      -- <u32 frame little-endian> + los 544 bytes de ese frame
      log_binario("oam_log.bin",
        string.char(frames % 256,
          math.floor(frames / 256) % 256,
          math.floor(frames / 65536) % 256,
          math.floor(frames / 16777216) % 256),
        a_bytes(oam))
    end
  end

  ---------------------------------------------------------------- linea
  local linea = string.format("F%04d vs=%s ", frames, tostring(vs))
  if prev_oam == nil then
    linea = linea .. "oam=INI cgram=INI"
  else
    linea = linea .. string.format("oam=%d cgram=%d", #dO, #dc)
  end
  linea = linea .. string.format(" vram=%d", vram_este)

  if prev_oam ~= nil then
    local partes = {}
    for _, c in ipairs(dO) do
      partes[#partes + 1] = string.format("o:$%04X=%d", c[1], c[2])
    end
    for _, c in ipairs(dc) do
      partes[#partes + 1] = string.format("c:$%04X=%d", c[1], c[2])
    end
    if #partes > 0 then
      linea = linea .. " | " .. table.concat(partes, " ")
    end
  end
  nota(linea .. "\n")

  prev_oam, prev_cgram = oam, cgram

  ---------------------------------------------------------------- captura
  if frames == FOTO then
    local ok = pcall(function() emu.takeScreenshot() end)
    local origen = carpeta .. "/pantalla.png"
    local destino = carpeta .. "/pantalla_" .. FOTO .. ".png"
    local movido = false
    if ok then
      movido = pcall(function()
        return os and os.rename and os.rename(origen, destino)
      end)
      if not movido then
        -- si no estaba ahi, se copia byte a byte desde donde este
        local h = io.open(origen, "rb")
        if h then
          local d = h:read("*a")
          h:close()
          movido = guardar(destino, d)
        end
      end
    end
    nota(string.format("\nF%04d: captura %s (%s)\n\n", frames,
      ok and "pedida" or "ERROR al llamar a takeScreenshot",
      movido and ("guardada en " .. destino)
             or "no se ha encontrado pantalla.png"))
  end

  if frames >= MAX then
    terminado = true
    escribir("listo.txt",
      string.format("volcado completo: %d frames, %d series de VRAM\n" ..
        "mirar volcado.txt, vram_f*.bin, oam_log.bin, cgram.bin\n",
        frames, vram_series))
    return false
  end
  return false
end

pcall(function() emu.addEventCallback(por_frame, 3) end)
escribir("arrancado.txt",
  "volcado.lua cargado; esperando al frame 1. Si no avanza, dar a Play.\n")
