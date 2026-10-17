-- cosecha.lua - camina el demo 15 minutos y cosecha TODOS los textos
-- del HUD: ventana de puntos (banda del marcador) y llamadas del arbitro
-- (banda 179..204 del buffer).  Dedupe por FIRMA de pixeles de texto
-- (blanco 0xE7E7E7 / sombra 0x290000): solo se vuelca cuando la firma
-- cambia.  Las llamadas exigen blanco>=6 Y sombra>=6 (el extractor agrupa
-- la banda de llamadas exigiendo sombra; el texto de titulo se queda fuera).
-- El tiebreak del demo (sets 6-6) dara los digitos 2,6,7,8,9.
-- Fichero por volcado: cabecera 32 B de WRAM + banda marcador
-- (filas buffer 14..37) + banda llamadas (179..204), todo ARGB LE 4B/px.
-- ORDEN DEL API 0.9: emu.read(addr, memType) - addr PRIMERO (decidido
-- con carga10: ROM[0x1000]=F0 solo con (0x1000, snesPrgRom)).
local NMI = 0x8276
local carpeta = emu.getScriptDataFolder()
local FIN = 54000          -- 15 min a 60 fps
local MAX_VENT = 45
local MAX_LLAM = 120
local WRAM = emu.memType.snesWorkRam

local frames = 0
local pantalla = nil
local firma_vent = ""
local firma_llam = ""
local n_vent = 0
local n_llam = 0

local function marca(txt)
    local f = io.open(carpeta .. "/cosecha.log", "a")
    if f ~= nil then
        f:write(txt .. "\n")
        f:close()
    end
end

marca("arranque carpeta=" .. carpeta)

local BANDA_V0, BANDA_V1 = 14, 37    -- filas del buffer: 7..30 del PNG
local BANDA_L0, BANDA_L1 = 179, 204  -- 168..203 del PNG (llamadas)

local function idx(x, y)
    return y * 256 + x + 1
end

-- firma + conteo de pixeles de texto en una banda
local function firma_banda(y0, y1)
    local t = {}
    local nblanco, nsombra = 0, 0
    for y = y0, y1 do
        local base = y * 256
        for x = 0, 255 do
            local v = pantalla[base + x + 1] & 0xFFFFFF
            if v == 0xE7E7E7 then
                nblanco = nblanco + 1
                t[#t + 1] = "B" .. base + x
            elseif v == 0x290000 then
                nsombra = nsombra + 1
                t[#t + 1] = "S" .. base + x
            end
        end
    end
    return table.concat(t), nblanco, nsombra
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
                local v = pantalla[idx(x, y)]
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

local function volcar_ventana(frames_n)
    local cab = lee_wram(0x130, 8) .. lee_wram(0x180, 8)
            .. lee_wram(0x194, 6) .. string.rep("\0", 10)
    escribe(string.format("vent_%05d.bin", frames_n), cab,
            BANDA_V0, BANDA_V1, BANDA_L0, BANDA_L1)
end

local function volcar_llamada(frames_n)
    local cab = lee_wram(0x130, 8) .. lee_wram(0x180, 8)
            .. lee_wram(0x194, 6) .. string.rep("\0", 10)
    escribe(string.format("llam_%05d.bin", frames_n), cab,
            BANDA_V0, BANDA_V1, BANDA_L0, BANDA_L1)
end

local function cb()
    frames = frames + 1
    if frames % 6000 == 0 then
        marca("f=" .. frames .. " vent=" .. n_vent .. " llam=" .. n_llam)
    end
    if frames >= FIN then
        marca("fin " .. FIN)
        emu.stop()
        return
    end
    pantalla = emu.getScreenBuffer()
    if pantalla == nil then
        return
    end
    -- ventana del marcador: subrayada gris en (20,31)
    local sub = (pantalla[idx(20, 31)] & 0xFFFFFF) == 0x424242
    local fv, nb, ns = firma_banda(BANDA_V0, BANDA_V1)
    if sub and nb >= 20 and fv ~= firma_vent and n_vent < MAX_VENT then
        firma_vent = fv
        n_vent = n_vent + 1
        local ok, err = pcall(volcar_ventana, frames)
        if ok then
            marca("OK vent " .. n_vent)
        else
            marca("ERR vent: " .. tostring(err))
        end
    end
    -- llamadas: >=6 blancos Y >=6 de sombra en la banda
    local fl, nb2, ns2 = firma_banda(BANDA_L0, BANDA_L1)
    if nb2 >= 6 and ns2 >= 6 and fl ~= firma_llam and n_llam < MAX_LLAM then
        firma_llam = fl
        n_llam = n_llam + 1
        local ok, err = pcall(volcar_llamada, frames)
        if ok then
            marca("OK llam " .. n_llam .. " f=" .. frames)
        else
            marca("ERR llam: " .. tostring(err))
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
