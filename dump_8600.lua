
local done = false
emu.addEventCallback(function()
    local f = emu.getState()['emu.frameCount']
    if f >= 2400 and not done then
        done = true
        local dump = {}
        for a = 0x8600, 0x8700 do
            local b = emu.read(a, emu.memType.snesWorkRam)
            table.insert(dump, string.format('%02X', b))
        end
        local out = io.open('R:/Documents/Mesen2/LuaScriptData/dump_8600.txt', 'w')
        for i = 1, #dump, 16 do
            local row = {}
            for j = 0, 15 do
                if i + j <= #dump then
                    table.insert(row, dump[i+j])
                end
            end
            out:write(string.format('%04X: %s\n', 0x8600 + i - 1, table.concat(row, ' ')))
        end
        out:close()
        print('DUMP COMPLETE AT FRAME ' .. f)
        emu.stop(0)
    end
end, emu.eventType.endFrame)
