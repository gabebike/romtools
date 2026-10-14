-- anim_jug.lua - ANIMACIONES DE LOS JUGADORES: OAM + CGRAM + VRAM + PNG,
--                FRAME A FRAME, DURANTE UN PARTIDO Com vs Com.
--
-- POR QUE EXISTE
-- =============
-- El clon dibuja hoy a los jugadores con UN SOLO sprite estatico
-- (assets/sprites/jugador_cerca.png).  Para copiar los MOVIMIENTOS hacen
-- falta las poses frame a frame y su duracion, y eso solo sale del
-- emulador: por cada frame del partido, la OAM (que objetos hay y donde),
-- la CGRAM (sus paletas), la VRAM (sus tiles) y la captura (para cotejar).
--
-- EL OAM LEIDO SI ES VALIDO (medido, contra la nota vieja de HALLAZGOS)
-- =====================================================================
-- HALLAZGOS 12.4 decia "OAM stale: el OAM leido no sirve (no cambia entre
-- pantallas)".  Esa conclusion no se sostiene:
--
--   * oam2.txt (frames 2600..2610) muestra los sprites MOVIENDOSE +2 px
--     por frame, entrada a entrada.
--   * oam_k0..k8 solo diferian en 12 entradas porque testrunner es
--     determinista y las nueve corridas volcaron el MISMO estado de
--     partido (mismos personajes, mismas posiciones); no era "stale",
--     era el mismo frame logico.
--   * Y lo que PRUEBA el caso: reconstruir los OBJ con la receta de
--     sprites_rom.py desde Example/oam6_f1.bin + cgram512 + vram64k y
--     cotejar con Example/pantalla6_f1.png da 729/729 pixeles EXACTOS
--     (100,00 %).  Con oam.bin vs pantalla.png, igual: 729/729.
--
-- Asi que este script vuelca OAM+CGRAM+CADA frame y confia en ella.
--
-- NAVEGACION (copiada medida de spc_comvscom.lua)
-- ==============================================
--   start en 700 (titulo) y en 950 (Exhibition).
--   GAME SELECT: dos "down" en 1150 y 1180 dejan el cursor en Com vs Com.
--   De 1250 en adelante ADAPTATIVO: screenshot cada 150 frames; si pesa
--   >= 20000 (pantalla de menu) se aprieta start 21 frames; si pesa
--   3000..19999 es la pantalla de juego y se PARA la navegacion.
--   Medido en la corrida previa (spc_comvscom/diario.txt): navegacion
--   terminada en el frame 2149 con tam=6001.
--
-- VRAM: CHECKPOINTS COMPLETOS + REGION 8 CADA FRAME
-- ==================================================
-- 65536 lecturas por frame se pasan del presupuesto de un segundo de CPU
-- por callback (el que advierte la propia ayuda de Mesen2; volcado.lua
-- existe por eso).  Asi que:
--
--   * checkpoint cada VRAM_CADA frames: VRAM COMPLETA con su frame, y
--     ademas se COMPARA con el primer checkpoint: si cambia, se anota en el
--     diario en cuanto pasa (VRAM CAMBIO).
--   * ADemas, CADA FRAME, la region 0x8000-0x8FFF (4096 bytes = tiles
--     0-127: los cuerpos de los jugadores).  Medido en la corrida previa
--     con tipo 17: esa region CHURREA (los checkpoints difieren 535-950
--     bytes ahi) y con los tiles del checkpoint mas cercano la
--     reconstruccion de jugadores salia a ~35 %.  Son las mismas 4096
--     lecturas que costaba el trozo rotatorio de antes, pero UTILES.
--   * La region 0x9000-0x9FFF (tiles 128-255: pelota, sombra, linieres)
--     NO cambia entre checkpoints (medido: 0 bytes) y el tile maximo en
--     los 30000 frames es 238 -> no hace falta volcarla por frame.
--
-- SALIDA (K:\Documents\Mesen2\LuaScriptData\anim_jug\)
-- ====================================================
--   diario.txt        navegacion, checkpoints de VRAM, aviso de cambios
--   f<NNNNN>.png      captura de CADA frame de partido (256x224)
--   oam.bin           por frame: <u32 le frame><544 bytes>
--   cgram.bin         por frame: <u32 le frame><512 bytes>
--   vram_f<NNNNN>.bin 65536 bytes, checkpoint con ese frame (tipo 17)
--   vram1_f<NNNNN>.bin 65536 bytes, tipo 1 en el mismo frame (contraste;
--                       NO es el VRAM del render: ver tipos_vram.lua)
--   vramobj.bin        por frame: <u32 le frame><4096 bytes de 0x8000>
--                       (los tiles de jugadores, que churrean)
--   listo.txt         al terminar los JUEGO_MAX frames de partido
--   arrancado.txt     en cuanto se carga
--
-- ARRANQUE (si Mesen2 GUI esta abierto, NO arranca en modo consola):
--   Mesen.exe --testrunner anim_jug.lua "smash.sfc" --timeout=1100

local carpeta = emu.getScriptDataFolder()
local diario = carpeta .. "/diario.txt"

local JUEGO_MAX = 30000   -- frames de partido que se vuelcan
local VRAM_CADA = 3000    -- cadencia de los checkpoints de VRAM
local OBJ_OFF = 0x8000    -- tiles 0-127 (cuerpos): churrean, van CADA frame
local OBJ_LEN = 4096
local LOG_CADA = 300      -- linea de diario cada N frames de partido

-- tamano con el que se IDENTIFICA cada region (medido, SNES; HALLAZGOS 12.2)
local ESPERA = { OAM = 544, CGRAM = 512, VRAM = 65536 }
-- NUMEROS MEDIDOS (HALLAZGOS 12.2): se USAN, no se buscan.  La primera
-- version de este script buscaba por tamano y se quedaba con el PRIMERO de
-- 65536 (el tipo 1); con el volcado de tipo 1 la reconstruccion salia
-- ruido (1,97 % contra la captura en vez de ~100).  Medido en
-- tipos_vram.lua con los cuatro tipos en el mismo frame: {1,21} son casi
-- iguales entre si pero NO son el VRAM del render (63825/65536 distintos
-- del 17), el 20 esta todo a cero, y el 17 es el que dieron las
-- reconstrucciones buenas (spc_pistas -> pista_reconstruye 97 %+).
local TABLA = { OAM = 18, CGRAM = 19, VRAM = 17 }
-- por si la version de Mesen cambia: backup por tamano (a igual tamano, el
-- PRIMERO menos el de la tabla)
local RESERVA = { OAM = 18, CGRAM = 19, VRAM = 17 }

local frames = 0
local tipo = {}
local capturando = false
local terminado = false
local capturados = 0
local n_png, n_oam, n_cgram, n_vram = 0, 0, 0, 0
local ultimo_ckpt = -999999
local vram_ref = nil          -- primer checkpoint completo (referencia)
local vram_ref_frame = 0
local n_vramobj = 0           -- volcados de la region 0x8000 (por frame)

local pulsaciones = {
  { 700, 720, "start", "titulo -> menu" },
  { 950, 970, "start", "Exhibition" },
  { 1150, 1165, "down", "GAME SELECT: bajar 1" },
  { 1180, 1195, "down", "GAME SELECT: bajar 2 -> Com vs Com" },
}
local ADAPTA_DESDE, ADAPTA_HASTA, ADAPTA_PASO = 1250, 7050, 150
local ADAPTA_TOPE = 12
local adaptas = 0
local adaptado = false
local ventana_adapta = nil

local function escribir(nombre, texto, modo)
  local h = io.open(carpeta .. "/" .. nombre, modo or "w")
  if h then h:write(texto); h:close(); return true end
  return false
end

local function ap(s)
  escribir("diario.txt", s .. "\n", "a")
  print(s)
end

local function guardar(nombre, cuerpo)
  local h = io.open(carpeta .. "/" .. nombre, "wb")
  if h then h:write(cuerpo); h:close(); return true end
  return false
end

local function log_bin(nombre, cuerpo)
  local h = io.open(carpeta .. "/" .. nombre, "ab")
  if h then h:write(cuerpo); h:close(); return true end
  return false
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

local function u32(f)
  return string.char(f % 256, math.floor(f / 256) % 256,
    math.floor(f / 65536) % 256, math.floor(f / 16777216) % 256)
end

---------------------------------------------------------------- 1) tipos
local function descubrir()
  local por_tam = {}
  for t = 0, 511 do
    local ok, n = pcall(emu.getMemorySize, t)
    if ok and type(n) == "number" and n > 0 then
      if not por_tam[n] then por_tam[n] = {} end
      table.insert(por_tam[n], t)
    end
  end
  local h = "# anim_jug.lua: tipos (tabla medida HALLAZGOS 12.2 primero, busqueda de respaldo)\n"
  local hay = false
  for _, nombre in ipairs({ "OAM", "CGRAM", "VRAM" }) do
    local tam = ESPERA[nombre]
    -- 1a opcion: el numero MEDIDO, pero solo si su tamano sigue siendo el esperado
    local elegido, via = nil, nil
    local medido = TABLA[nombre]
    local okm, nm = pcall(emu.getMemorySize, medido)
    if okm and nm == tam then
      elegido, via = medido, "tabla"
    else
      -- respaldo: primer tipo con ese tamano (CON AVISO: es lo que fallo la
      -- primera vez con VRAM, 4 tipos de 65536 y gano el 1)
      local cands = por_tam[tam]
      if cands and #cands > 0 then
        elegido, via = cands[1], "tamano"
      end
    end
    if elegido then
      tipo[nombre] = elegido
      hay = true
      h = h .. string.format("  %-6s tamano=%6d tipo=%d via=%s\n",
        nombre, tam, elegido, via)
    else
      h = h .. string.format("  %-6s tamano=%6d NO ENCONTRADO\n", nombre, tam)
    end
  end
  h = h .. "# candidates por tamano para referencia:\n"
  for _, nombre in ipairs({ "OAM", "CGRAM", "VRAM" }) do
    local cands = por_tam[ESPERA[nombre]]
    if cands then
      h = h .. string.format("  %-6s tamano=%6d -> {%s}\n",
        nombre, ESPERA[nombre], table.concat(cands, ","))
    end
  end
  escribir("cabecera.txt", h)
  return hay
end

---------------------------------------------------------------- 2) entradas
local function en_encuesta()
  for _, p in ipairs(pulsaciones) do
    if frames >= p[1] and frames <= p[2] then
      pcall(function() emu.setInput({ [p[3]] = true }, 0) end)
      if frames == p[1] then
        ap("PULSA " .. p[3] .. " frame=" .. (tonumber(emu.getState()["frameCount"]) or 0)
          .. " motivo=" .. p[4])
      end
      return
    end
  end
  if ventana_adapta and frames >= ventana_adapta[1] and frames <= ventana_adapta[2] then
    pcall(function() emu.setInput({ ["start"] = true }, 0) end)
    if frames == ventana_adapta[1] then
      ap("PULSA start frame=" .. (tonumber(emu.getState()["frameCount"]) or 0)
        .. " motivo=adaptativo (menu)")
    end
    return
  end
  pcall(function() emu.setInput({}, 0) end)
end

local function adaptativo()
  if adaptado or capturando or frames < ADAPTA_DESDE or frames > ADAPTA_HASTA then return end
  if (frames - ADAPTA_DESDE) % ADAPTA_PASO ~= 0 then return end
  local f = tonumber(emu.getState()["frameCount"]) or 0
  local ok, png = pcall(function() return emu.takeScreenshot() end)
  if not ok or type(png) ~= "string" then
    ap("adaptativo: captura fallida frame=" .. f .. ": " .. tostring(png))
    return
  end
  local tam = #png
  if tam >= 20000 and adaptas < ADAPTA_TOPE then
    adaptas = adaptas + 1
    ventana_adapta = { frames + 1, frames + 21 }
    ap(string.format("adaptativo frame=%d tam=%d (menu) -> aprieta (%d)", f, tam, adaptas))
  elseif tam >= 3000 then
    adaptado = true
    ventana_adapta = nil
    ap(string.format("adaptativo frame=%d tam=%d (pantalla de juego) -> PARTIDO", f, tam))
    ap(string.format("# empieza la captura: OAM+CGRAM+CADA frame, VRAM cada %d", VRAM_CADA))
  else
    ap(string.format("adaptativo frame=%d tam=%d (negro) -> se espera", f, tam))
  end
end

---------------------------------------------------------------- 3) VRAM
local function checkpoint_vram(f)
  local v = lee(0, ESPERA.VRAM, tipo.VRAM)
  local nombre = string.format("vram_f%05d.bin", frames)
  if guardar(nombre, v) then
    n_vram = n_vram + 1
    -- contraste: el tipo 1 (casi-alias del 21, NO el del render) en el MISMO
    -- frame, para HALLAZGOS: sirve para ver si la relacion {1,21} vs 17 del
    -- titulo (tipos_vram.lua) se mantiene en partido.
    local v1 = lee(0, ESPERA.VRAM, 1)
    guardar(string.format("vram1_f%05d.bin", frames), v1)
    local dif1 = 0
    for i = 1, ESPERA.VRAM do
      if v1:byte(i) ~= v:byte(i) then dif1 = dif1 + 1 end
    end
    ap(string.format("VRAM checkpoint #%d %s (tipo 1 mismo frame: %d/65536 distintos)",
      n_vram, nombre, dif1))
    if vram_ref == nil then
      vram_ref = v
      vram_ref_frame = frames
      ap(string.format("VRAM checkpoint #%d %s (referencia) frame=%d", n_vram, nombre, f))
    elseif v == vram_ref then
      ap(string.format("VRAM checkpoint #%d %s == referencia (frame %d): ESTATICA",
        n_vram, nombre, vram_ref_frame))
    else
      -- contar los bytes que difieren sin inventar nada
      local malos = 0
      for i = 1, ESPERA.VRAM do
        if v:byte(i) ~= vram_ref:byte(i) then malos = malos + 1 end
      end
      ap(string.format(
        "VRAM CAMBIO checkpoint #%d %s: %d bytes distintos de la referencia (frame %d)",
        n_vram, nombre, malos, vram_ref_frame))
    end
  end
end

local function vram_obj(f)
  -- region 0x8000-0x8FFF por frame (los tiles de jugadores churrean; ver
  -- la cabecera).  <u32 frame><4096 bytes> en vramobj.bin.
  local v = lee(OBJ_OFF, OBJ_LEN, tipo.VRAM)
  if log_bin("vramobj.bin", u32(frames) .. v) then
    n_vramobj = n_vramobj + 1
  end
end

---------------------------------------------------------------- 4) frame
local function por_frame()
  if terminado then return false end
  frames = frames + 1
  local f = tonumber(emu.getState()["frameCount"]) or 0

  if frames == 1 then
    escribir("arrancado.txt", "anim_jug.lua cargada; si no avanza, dar a Play.\n")
    if not descubrir() then
      terminado = true
      ap("SE PARA: no se encontraron los tipos de memoria (mirar cabecera.txt).")
      return false
    end
    ap("ANIM_JUG: volcado de animaciones de jugador en partido Com vs Com")
    ap(string.format("# tipos: OAM=%d CGRAM=%d VRAM=%d", tipo.OAM, tipo.CGRAM, tipo.VRAM))
    ap(string.format("# partido: OAM+CGRAM+CADA frame, PNG cada frame, VRAM cada %d",
      VRAM_CADA))
  end

  adaptativo()

  ------------------------------------------------------------- captura
  if not capturando and adaptado then
    capturando = true
    -- negativo para que el PRIMER frame de partido ya haga checkpoint de VRAM
    ultimo_ckpt = capturados - VRAM_CADA
  end

  if capturando then
    -- PNG
    local ok, png = pcall(function() return emu.takeScreenshot() end)
    if ok and type(png) == "string" and #png > 100
        and guardar(string.format("f%05d.png", frames), png) then
      n_png = n_png + 1
    else
      ap(string.format("PNG FALLIDO frame=%d: %s", f, tostring(png):sub(1, 60)))
    end

    -- OAM y CGRAM, con su frame delante
    local oam = lee(0, ESPERA.OAM, tipo.OAM)
    if log_bin("oam.bin", u32(frames) .. oam) then n_oam = n_oam + 1 end
    local cgram = lee(0, ESPERA.CGRAM, tipo.CGRAM)
    if log_bin("cgram.bin", u32(frames) .. cgram) then n_cgram = n_cgram + 1 end

    -- VRAM: checkpoint cada VRAM_CADA y region 8 (tiles de jugadores) CADA frame
    if capturados - ultimo_ckpt >= VRAM_CADA then
      ultimo_ckpt = capturados
      checkpoint_vram(f)
    end
    vram_obj(f)

    capturados = capturados + 1

    if capturados % LOG_CADA == 0 then
      ap(string.format("F%05d emu=%d capturados=%d png=%d oam=%d cgram=%d vram=%d vobj=%d",
        frames, f, capturados, n_png, n_oam, n_cgram, n_vram, n_vramobj))
    end

    if capturados >= JUEGO_MAX then
      terminado = true
      checkpoint_vram(f)
      escribir("listo.txt", string.format(
        "anim_jug completo: %d frames de partido, png=%d oam=%d cgram=%d vram=%d vobj=%d\n",
        capturados, n_png, n_oam, n_cgram, n_vram, n_vramobj))
      ap(string.format("LISTO: %d frames de partido (png=%d oam=%d cgram=%d vram=%d vobj=%d)",
        capturados, n_png, n_oam, n_cgram, n_vram, n_vramobj))
      return false
    end
  end
  return false
end

emu.addEventCallback(en_encuesta, emu.eventType.inputPolled)
emu.addEventCallback(por_frame, emu.eventType.endFrame)
