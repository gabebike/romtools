-- cosecha.lua - v4: v3.1 + ESTABILIZACION (vuelca solo cuando el hash
-- de la banda lleva 6 muestras quietas = 12 frames: los sprites que
-- cruzan el area del marcador -transicion de set f10834, red al net
-- f15082- cambiaban el hash cada frame y re-disparaban dumps falsos).
-- daba pantalla incompleta: "nil & 0xFFFFFF" fuera de pcall mataba el
-- callback y el testRunner salia limpio).  La defensa nil NO se hace
-- por pixel (una llamada a funcion por pixel dejo el probe a 4,4 fps):
-- se valida una vez por frame con #pantalla (faltarian >=52480) y si
-- aun asi hubiera un hueco, el pcall lo registra y el frame siguiente
-- sigue.  Hash de la banda del marcador limitado a col<=92 (el texto
-- mide x0=12..85; los sprites que cruzan la banda en cols>=95
-- -transicion de set, f10834- re-disparaban dumps falsos) y CHECKPOINT
-- de savestate cada 3000 frames con reanudacion en la primera vuelta.
-- API 0.9: emu.read(addr, memType), emu.write(addr, value, memType).
-- Fichero: cabecera 32 B de WRAM + banda marcador (buffer 14..37) +
-- banda llamadas (buffer 179..204), ARGB LE 4B/px.
local NMI = 0x8276
local carpeta = emu.getScriptDataFolder()
local FIN = 54000          -- 15 min a 60 fps
local MAX_VENT = 45
local MAX_LLAM = 120
local WRAM = emu.memType.snesWorkRam
local MOD = 1099511627776  -- 2^40 (< 2^53: doble exacto)

local frames = 0
local pantalla = nil
local hash_vent = -1
local hash_llam = -1
local n_vent = 0
local n_llam = 0
local reanudado = false
local ultimo_err = nil
local n_err = 0
local cortos = 0
local hprev_vent, est_vent = -1, 0
local hprev_llam, est_llam = -1, 0

local function marca(txt)
    local f = io.open(carpeta .. "/cosecha.log", "a")
    if f ~= nil then
        f:write(txt .. "\n")
        f:close()
    end
end

marca("arranque v3 carpeta=" .. carpeta)

local BANDA_V0, BANDA_V1 = 14, 37    -- filas del buffer: 7..30 del PNG
local BANDA_L0, BANDA_L1 = 179, 204  -- 168..203 del PNG (llamadas)
local COL_V = 92                    -- texto del marcador <= x=85

local function idx(x, y)
    return y * 256 + x + 1
end

-- conteo rapido de blancos con salida temprana (deteccion de llamadas).
-- Indice directo: el guard ya valido el buffer entero (#pantalla).
local function cuenta_blancos(y0, y1)
    local n = 0
    for y = y0, y1 do
        local base = y * 256
        for x = 0, 255 do
            if (pantalla[base + x + 1] & 0xFFFFFF) == 0xE7E7E7 then
                n = n + 1
                if n >= 6 then
                    return n
                end
            end
        end
    end
    return n
end

-- hash + conteos de pixeles de texto en una banda (hasta col xmax)
local function hash_banda(y0, y1, xmax)
    local h = 0
    local nb, ns = 0, 0
    for y = y0, y1 do
        local base = y * 256
        for x = 0, xmax do
            local v = pantalla[base + x + 1] & 0xFFFFFF
            local i = base + x + 1
            if v == 0xE7E7E7 then
                nb = nb + 1
                h = (h * 31 + i) % MOD
            elseif v == 0x290000 then
                ns = ns + 1
                h = (h * 131 + i) % MOD
            end
        end
    end
    return h, nb, ns
end

local function lee_wram(dir, n)
    local t = {}
    for i = 0, n - 1 do
        t[i + 1] = string.char(emu.read(dir + i, WRAM))
    end
    return table.concat(t)
end

local function escribe(nombre, cab, y0v, y1v, y0l, y1l)
    local f = io.open(carpeta .. "/" .. nombre, "wb")
    if f == nil then
        marca("ERR io " .. nombre)
        return
    end
    f:write(cab)
    local t = {}
    local n = 0
    for _, rango in ipairs({{y0v, y1v}, {y0l, y1l}}) do
        for y = rango[1], rango[2] do
            for x = 0, 255 do
                local v = pantalla[idx(x, y)] or 0
                n = n + 1
                t[n] = string.char(v & 0xFF, (v >> 8) & 0xFF,
                        (v >> 16) & 0xFF, (v >> 24) & 0xFF)
                if n == 1024 then
                    f:write(table.concat(t))
                    t = {}
                    n = 0
                end
            end
        end
    end
    if n > 0 then
        f:write(table.concat(t))
    end
    f:close()
    marca("volcado " .. nombre)
end

local function volcar(sufijo, frames_n)
    local cab = lee_wram(0x130, 8) .. lee_wram(0x180, 8)
            .. lee_wram(0x194, 6) .. string.rep("\0", 10)
    escribe(string.format("%s_%05d.bin", sufijo, frames_n), cab,
            BANDA_V0, BANDA_V1, BANDA_L0, BANDA_L1)
end

local function guarda_estado()
    local ok, st = pcall(emu.createSavestate)
    if not ok or type(st) ~= "string" then
        marca("ERR estado: " .. tostring(st))
        return
    end
    local f = io.open(carpeta .. "/estado.bin", "wb")
    if f == nil then
        return
    end
    f:write(st)
    f:close()
    local m = io.open(carpeta .. "/estado.meta", "w")
    if m ~= nil then
        m:write(tostring(frames))
        m:close()
    end
    marca("checkpoint f=" .. frames)
end

local function intenta_reanudar()
    local m = io.open(carpeta .. "/estado.meta", "rb")
    if m == nil then
        return
    end
    local n = tonumber(m:read("a") or "")
    m:close()
    local f = io.open(carpeta .. "/estado.bin", "rb")
    if f == nil or n == nil or n <= 0 then
        return
    end
    local st = f:read("a")
    f:close()
    local ok, err = pcall(emu.loadSavestate, st)
    if ok then
        frames = n
        marca("reanudado en f=" .. n)
    else
        marca("ERR reanudar: " .. tostring(err))
    end
end

local function cb_interno()
    if not reanudado then
        reanudado = true
        intenta_reanudar()
    end
    frames = frames + 1
    if frames % 300 == 0 then
        marca(string.format("vivo f=%d vent=%d llam=%d", frames, n_vent, n_llam))
        if frames % 3000 == 0 then
            guarda_estado()
        end
    end
    if frames >= FIN then
        marca("fin " .. FIN)
        emu.stop()
        return
    end
    if frames % 2 ~= 0 then
        return
    end
    pantalla = emu.getScreenBuffer()
    if pantalla == nil then
        return
    end
    if #pantalla < 52480 then
        -- buffer incompleto (transicion): frame descartado; si
        -- persiste el pcall lo registrara si algo suelta un hueco real.
        cortos = cortos + 1
        if cortos == 30 then
            marca("aviso: " .. cortos .. " frames con pantalla corta" ..
                    " (#=" .. #pantalla .. ")")
        end
        return
    end
    -- ventana del marcador: subrayada gris en (20,31).  Se vuelca solo
    -- cuando el hash lleva 6 muestras (=12 frames) QUIETO: los sprites
    -- que cruzan el area del marcador (transicion de set f10834, red
    -- al net f15082) cambiaban el hash cada frame y re-disparaban.
    if (pantalla[idx(20, 31)] & 0xFFFFFF) == 0x424242 and n_vent < MAX_VENT then
        local h, nb, ns = hash_banda(BANDA_V0, BANDA_V1, COL_V)
        if h ~= hprev_vent then
            hprev_vent = h
            est_vent = 0
        else
            est_vent = est_vent + 1
        end
        if est_vent == 6 and nb >= 20 and h ~= hash_vent then
            hash_vent = h
            n_vent = n_vent + 1
            local ok, err = pcall(volcar, "vent", frames)
            if not ok then
                marca("ERR vent: " .. tostring(err))
            end
        end
    elseif n_llam < MAX_LLAM and cuenta_blancos(BANDA_L0, BANDA_L1) >= 6 then
        local h, nb, ns = hash_banda(BANDA_L0, BANDA_L1, 255)
        if h ~= hprev_llam then
            hprev_llam = h
            est_llam = 0
        else
            est_llam = est_llam + 1
        end
        if est_llam == 6 and nb >= 6 and ns >= 6 and h ~= hash_llam then
            hash_llam = h
            n_llam = n_llam + 1
            local ok, err = pcall(volcar, "llam", frames)
            if not ok then
                marca("ERR llam: " .. tostring(err))
            end
        end
    end
end

local function cb()
    local ok, err = pcall(cb_interno)
    if not ok then
        n_err = n_err + 1
        local e = tostring(err)
        if e ~= ultimo_err then
            ultimo_err = e
            marca(string.format("ERR cb f=%d n=%d: %s", frames, n_err, e))
        end
    end
end

local ok, err = pcall(emu.addMemoryCallback, cb, emu.callbackType.exec,
        NMI, NMI, emu.memType.snesMemory)
if not ok then
    marca("addMemoryCallback fallo: " .. tostring(err))
else
    marca("callback registrado")
end
