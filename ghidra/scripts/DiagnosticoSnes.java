// Diagnostico del desensamblado 65816 en esta ROM.
//
// Responde tres preguntas, en orden:
//   1. el lenguaje 65816 decodifica a mano los bytes de 80:8000?
//   2. el Disassembler crea instrucciones si le doy un AddressSet explicito?
//   3. que mensajes emite (listener) cuando se niega?
//
// Se corre sobre el proyecto ya importado, sin reimportar:
//   analyzeHeadless <proyecto> smash_snes -process smash_eu.sfc -noanalysis
//       -scriptPath scripts -postScript DiagnosticoSnes.java
//
//@category SNES

import ghidra.app.script.GhidraScript;
import ghidra.program.disassemble.Disassembler;
import ghidra.program.disassemble.DisassemblerMessageListener;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.address.AddressSpace;
import ghidra.program.model.lang.InstructionPrototype;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.mem.DumbMemBufferImpl;
import ghidra.program.model.mem.MemBuffer;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;

public class DiagnosticoSnes extends GhidraScript {

    private String hex(Address a, int n) throws Exception {
        StringBuilder sb = new StringBuilder();
        Memory m = currentProgram.getMemory();
        for (int i = 0; i < n; i++) {
            sb.append(String.format("%02X ", m.getByte(a.add(i)) & 0xFF));
        }
        return sb.toString().trim();
    }

    @Override
    public void run() throws Exception {
        AddressSpace esp = currentProgram.getAddressFactory().getDefaultAddressSpace();
        Address a = esp.getAddress(0x808000L);

        println("lenguaje        = " + currentProgram.getLanguageID());
        println("bloque de 808000= " + currentProgram.getMemory().getBlock(a));
        println("bytes           = " + hex(a, 16));
        println("instruccion ya? = " + currentProgram.getListing().getInstructionAt(a));

        // 1. Estado del listing en la entrada (lo que ya hay guardado).
        for (long off : new long[] { 0x808000L, 0x8188A1L, 0x8192A2L }) {
            Address x = esp.getAddress(off);
            println(String.format("%06x: bloque=%s instruccion=%s",
                    off, currentProgram.getMemory().getBlock(x),
                    currentProgram.getListing().getInstructionAt(x)));
        }

        // 2. Disassembler con AddressSet explicito y listener que imprime.
        DisassemblerMessageListener listener = new DisassemblerMessageListener() {
            @Override
            public void disassembleMessageReported(String msg) {
                println("DISASM MENSAJE: " + msg);
            }
        };
        Disassembler d = Disassembler.getDisassembler(currentProgram, monitor, listener);
        println("disassembler    = " + d);

        AddressSet solo = new AddressSet(a, a.add(15));
        AddressSet roto = d.disassemble(solo, null, true);
        println("disassemble(set) devolvio " + roto.getNumAddresses() + " direcciones, "
                + roto + "  (0 = todo bien; las que quedan son las que fallaron)");
        println("instruccion     = " + currentProgram.getListing().getInstructionAt(a));
        int n = 0;
        for (Instruction i : currentProgram.getListing().getInstructions(a, true)) {
            println("  " + i.getAddress() + "  " + i);
            if (++n >= 8) break;
        }
        if (n == 0) {
            println("  (ninguna instruccion creada)");
        }

        // 3. Mismo test en una direccion que deberia ser una funcion conocida.
        for (long off : new long[] { 0x8188A1L, 0x8192A2L }) {
            Address x = esp.getAddress(off);
            AddressSet antes = new AddressSet(x, x.add(3));
            boolean tenia = currentProgram.getListing().getInstructionAt(x) != null;
            AddressSet fallo = d.disassemble(x, null, true);
            int total = 0;
            for (Instruction i : currentProgram.getListing().getInstructions(x, true)) {
                total++;
                if (total >= 5) break;
            }
            println(String.format("%06x: tenia=%s fallo=%d instrucciones_ahora=%d primero=%s",
                    off, tenia, fallo.getNumAddresses(), total,
                    currentProgram.getListing().getInstructionAt(x)));
        }
    }
}
