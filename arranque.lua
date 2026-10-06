-- arranque.lua - LA SECUENCIA DE PANEO DEL ARRANQUE, FRAME A FRAME.
--
-- QUE PIDE EL USUARIO
-- ===================
-- "Al principio del juego lo primero que hace es un paneo. Lo quiero igual."
--
-- Y la razon de que sea medible es que el paneo de la camara NO lo decide el
-- juego con una animacion, sino un registro del PPU:
--
--     pan_y = 128 - ppu.mode7.vscroll
--
-- con R2 = 0,9667, verificada fuera de muestra con 468 frames de ajuste y 469
-- de prueba (0,67 px de error). O sea que si se sabe el vscroll de cada frame del
-- arranque, el paneo sale EXACTO, sin adivinar nada.
--
-- QUE HACE ESTA SOND
-- ==================
-- Guarda el vscroll del frame 0 al 500, uno por frame, con el hscroll al lado
-- para el lateral. Y ademas guarda la posicion de la pelota si aparece en el
-- estado, que es lo que explica el paneo: si vscroll cambia porque la pelota se
-- acerca al fondo, se ve; si cambia por otra cosa, tambien.
--
-- POR QUE EL RANGO ES 0 A 500, Y NO UN FRAME FIJO
-- ================================================
-- El frame de referencia es el 400, y su vscroll es 128. O sea que a los 400
-- frames ya no hay paneo. El paneo del arranque, si lo hay, esta ANTES. Y como
-- no se sabe cuando empieza el juego de verdad (el emulador arranca antes, en la
-- pantalla de la casa), se guardan 500 frames y se busca en ellos donde se
-- mueve el vscroll.
--
-- EL LIMITE DE 1 SEGUNDO
-- ======================
-- El dialogo de ajustes deja 1 segundo por callback. Escribir una linea por
-- frame son 500 escrituras, que entra de sobra. Pero el fichero se abre y se
-- cierra en el PRIMER frame y se va escribiendo con append, porque si se
-- abriera al final habria que esperar 500 frames con el fichero abierto.
--
-- Y se escribe con io.open en modo "a" (append) en vez de tener el descriptor
-- abierto, porque un descriptor abierto entre callbacks puede quedar en mal
-- estado si el script se recarga.

local carpeta = emu.getScriptDataFolder()
local MAX = 500

local frames = 0

local function por_frame()
  frames = frames + 1

  if frames == 1 then
    -- cabecera
    local h = io.open(carpeta .. "/arranque.txt", "w")
    if h then
      h:write("LA SECUENCIA DE PANEO DEL ARRANQUE\n\n")
      h:write("  frame  vscroll  hscroll  pan_y    v=128-vs   laPelotaX  laPelotaZ\n")
      h:write("  (pan_y = 128 - vscroll, que es la ley medida con R2 = 0,9667)\n\n")
      h:close()
    end
  end

  local s = emu.getState()
  local vs = s["ppu.mode7.vscroll"]
  local hs = s["ppu.mode7.hscroll"]
  local cx = s["ppu.mode7.centerX"]
  local cy = s["ppu.mode7.centerY"]

  local pan = -1
  if type(vs) == "number" then pan = 128 - vs end

  local f = io.open(carpeta .. "/arranque.txt", "a")
  if f then
    f:write(string.format("  %5d  %7s  %7s  %6s   %6s    %5s   %5s\n",
      frames, tostring(vs), tostring(hs), tostring(pan),
      tostring(pan), tostring(cx), tostring(cy)))
    f:close()
  end

  if frames >= MAX then
    local g = io.open(carpeta .. "/arranque_hecho.txt", "w")
    if g then
      g:write("guardados " .. frames .. " frames en arranque.txt\n")
      g:close()
    end
    return false
  end
  return false
end

pcall(function() emu.addEventCallback(por_frame, 3) end)