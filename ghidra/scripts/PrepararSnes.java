// Prepara la ROM SNES antes del analisis automatico:
//   1. imprime los bloques de memoria (para diagnostico),
//   2. marca como ejecutables los bloques de ROM,
//   3. crea punto de entrada en el vector de reset.
//
// Sin esto el analizador "Disassemble" no arranca y el export sale con 0
// funciones (medido el 14 nov 2026 con ghidra-snes 12.0.4).
//
//@category SNES

import ghidra.app.script.GhidraScript;
import ghidra.app.services.Analyzer;
import ghidra.app.plugin.core.analysis.AutoAnalysisManager;
import ghidra.program.model.address.Address;
import ghidra.program.model.mem.MemoryBlock;

public class PrepararSnes extends GhidraScript {

    private boolean esRom(MemoryBlock b) {
        long ini = b.getStart().getOffset();
        // LoROM canonico: 80-FF:8000-FFFF (offset >= 0x800000).
        // Espejo de sistema: 00:8000-00:FFFF (offset 0x008000-0x00FFFF).
        if (ini >= 0x800000L) return true;
        return ini >= 0x008000L && ini < 0x010000L;
    }

    @Override
    public void run() throws Exception {
        println("== bloques ==");
        for (MemoryBlock b : currentProgram.getMemory().getBlocks()) {
            println(String.format("%-24s %06x-%06x  r=%s w=%s x=%s  vol=%s",
                    b.getName(),
                    b.getStart().getOffset(), b.getEnd().getOffset(),
                    b.isRead(), b.isWrite(), b.isExecute(), b.isVolatile()));
        }

        int marcados = 0;
        for (MemoryBlock b : currentProgram.getMemory().getBlocks()) {
            if (esRom(b) && !b.isExecute()) {
                b.setExecute(true);
                marcados++;
            }
        }
        println("bloques ROM marcados ejecutables: " + marcados);

        // Vector de reset: en la SNES esta en 00:FFFC/FFFD (espejo de 80:FFFC).
        Address vec = currentProgram.getAddressFactory().getDefaultAddressSpace()
                .getAddress(0x00FFFC);
        try {
            int lo = currentProgram.getMemory().getByte(vec) & 0xFF;
            int hi = currentProgram.getMemory().getByte(vec.add(1)) & 0xFF;
            long destino = ((long) hi << 8) | lo;
            Address entrada = currentProgram.getAddressFactory().getDefaultAddressSpace()
                    .getAddress(0x800000L | destino);
            println(String.format("vector de reset: %04x -> %06x", destino, entrada.getOffset()));
            if (getSymbolAt(entrada) == null) {
                createLabel(entrada, "reset", true);
            }
            createFunction(entrada, "reset");
            println("punto de entrada creado en " + entrada);
        } catch (Exception e) {
            println("no pude leer el vector de reset: " + e);
        }

        // Diagnostico compacto + desactivacion de los analizadores que no
        // entienden el espacio de 24 bits del 65816.
        //   "Constant Propagation" aborta con
        //   "Not a valid Address on instruction at ..." y tumba el analisis.
        ghidra.framework.options.Options opts =
                currentProgram.getOptions(ghidra.program.model.listing.Program.ANALYSIS_PROPERTIES);
        String[] quitar = {
            "Constant Propagation",
            "Decompiler Switch Analysis",
            "Call Convention ID",
            "Stack"
        };
        for (String n : quitar) {
            boolean existia = opts.contains(n);
            opts.setBoolean(n, false);
            println("opcion " + n + ": existia=" + existia + " -> " + opts.getBoolean(n, true));
        }

        // Ancla extra: la cabecera LoROM vive en 80:FFC0.
        Address cab = currentProgram.getAddressFactory().getDefaultAddressSpace()
                .getAddress(0x80FFC0L);
        if (getSymbolAt(cab) == null) {
            createLabel(cab, "cabecera_rom", false);
        }
    }
}
