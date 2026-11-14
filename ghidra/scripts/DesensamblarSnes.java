// Desensamblado controlado para ROMs SNES con ghidra-snes.
//
// Por que existe: el analisis automatico de Ghidra aborta en esta ROM con
//   "Not a valid Address on instruction at 808078"
// dentro de ConstantPropagationAnalyzer.  Ese analizador no registra opcion
// (es prototipo), asi que no se puede apagar por opciones y tumba la corrida
// entera.  Solucion medida: importar con -noanalysis y desensamblar aca.
//
// Estrategia (descenso recursivo desde las raices reales, no barrido ciego):
//   1. siembra las 10 entradas de la tabla de vectores del 65816
//      (00:FFE4..00:FFFF, espejo de la cabecera LoROM en el fichero),
//   2. siembra las direcciones ya medidas con Mesen (fichero de semillas,
//      argumento del script),
//   3. repite pasadas siguiendo los destinos de JSR/JSL/JMP hasta que no
//      aparezcan destinos nuevos.
//
// Medido el 14 nov 2026: el Disassembler de Ghidra 12.1.4 + ghidra-snes 12.0.4
// funciona bien sobre esta ROM (crea instrucciones y devuelve el conjunto de
// direcciones que no pudo decodificar).  Lo que fallaba era el analisis
// automatico, no el desensamblador.
//
//@category SNES

import ghidra.app.script.GhidraScript;
import ghidra.program.disassemble.Disassembler;
import ghidra.program.disassemble.DisassemblerMessageListener;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.address.AddressSpace;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.symbol.Reference;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.util.LinkedHashSet;
import java.util.Set;

public class DesensamblarSnes extends GhidraScript {

    // Tabla de vectores del 65816 dentro del banco 00 (espejo del fichero en
    // 0x7FE4..0x7FFF para LoROM).  Son las unicas raices que el juego garantiza.
    private static final long[] VECTORES = {
        0x00FFE4L, 0x00FFE6L, 0x00FFE8L, 0x00FFEAL, 0x00FFEEL,
        0x00FFF4L, 0x00FFF8L, 0x00FFFAL, 0x00FFFCL, 0x00FFFEL
    };

    private AddressSpace esp;
    private Disassembler dis;

    private int leerVector(Address a) throws Exception {
        int lo = currentProgram.getMemory().getByte(a) & 0xFF;
        int hi = currentProgram.getMemory().getByte(a.add(1)) & 0xFF;
        return (hi << 8) | lo;
    }

    /** Desensambla desde a; devuelve cuantas instrucciones nuevas aparecieron. */
    private int sembrar(Address a, String etiqueta) {
        if (currentProgram.getMemory().getBlock(a) == null) {
            println("  " + String.format("%06x", a.getOffset()) + " fuera de memoria (" + etiqueta + ")");
            return 0;
        }
        boolean tenia = currentProgram.getListing().getInstructionAt(a) != null;
        AddressSet fallo = dis.disassemble(a, null, true);
        boolean creada = false;
        if (!tenia) {
            try {
                createFunction(a, null);
                creada = true;
            } catch (Exception e) {
                // ya hay funcion que contiene la direccion, o solapamiento
            }
        }
        if (fallo.getNumAddresses() > 0) {
            println("  " + String.format("%06x", a.getOffset()) + " " + etiqueta
                    + ": " + fallo.getNumAddresses() + " direcciones no decodificables");
        }
        return creada ? 1 : 0;
    }

    @Override
    public void run() throws Exception {
        esp = currentProgram.getAddressFactory().getDefaultAddressSpace();
        dis = Disassembler.getDisassembler(currentProgram, monitor, new DisassemblerMessageListener() {
            @Override
            public void disassembleMessageReported(String msg) {
                // Ruidoso: solo los errores que no sean "bad instruction".
                if (msg != null && !msg.toLowerCase().contains("bad instruction")) {
                    println("  DISASM: " + msg);
                }
            }
        });

        // 1. Raices: vectores del 65816.
        Set<Address> raices = new LinkedHashSet<>();
        for (long v : VECTORES) {
            Address vector = esp.getAddress(v);
            int destino = leerVector(vector);
            Address entrada = esp.getAddress(0x800000L | destino);
            println(String.format("vector %06x = %04x -> %06x", v, destino, entrada.getOffset()));
            raices.add(entrada);
        }

        println("== siembra ==");
        int funciones = 0;
        for (Address a : raices) {
            if (monitor.isCancelled()) return;
            funciones += sembrar(a, "vector");
        }
        println("funciones sembradas: " + funciones);

        // 1b. Semillas externas: direcciones ya medidas con Mesen (sondas).
        //     Formato del fichero: una direccion hex por linea (8188A1, 81:92A2
        //     o $81:92A2); el resto de la linea, tras #, es comentario.
        String[] args = getScriptArgs();
        if (args != null && args.length > 0) {
            File f = new File(args[0]);
            if (!f.exists()) {
                println("no encuentro semillas: " + f);
            } else {
                println("== semillas de " + f + " ==");
                int n = 0;
                BufferedReader br = new BufferedReader(new FileReader(f));
                String linea;
                while ((linea = br.readLine()) != null && !monitor.isCancelled()) {
                    int corte = linea.indexOf('#');
                    if (corte >= 0) linea = linea.substring(0, corte);
                    linea = linea.trim().replace("$", "").replace("0x", "").replace("0X", "");
                    if (linea.isEmpty()) continue;
                    long off;
                    try {
                        if (linea.contains(":")) {
                            String[] p = linea.split(":");
                            off = ((Long.parseLong(p[0], 16) & 0xFF) << 16)
                                    | (Long.parseLong(p[1], 16) & 0xFFFF);
                        } else {
                            off = Long.parseLong(linea, 16);
                        }
                    } catch (NumberFormatException e) {
                        println("  semilla invalida: " + linea);
                        continue;
                    }
                    n += sembrar(esp.getAddress(off), "semilla");
                }
                br.close();
                println("funciones nuevas por semillas: " + n);
                funciones += n;
            }
        }

        // 2. Pasadas: definir funcion en cada destino de llamada/salto que
        //    todavia no sea entrada de funcion.  El destino puede tener ya
        //    instrucciones (el seguimiento de flujo las creo), asi que la
        //    condicion es getFunctionAt, no la existencia de instruccion.
        Set<Address> intentadas = new LinkedHashSet<>();
        for (int pasada = 0; pasada < 8 && !monitor.isCancelled(); pasada++) {
            Set<Address> pendientes = new LinkedHashSet<>();
            int llamadas = 0;
            InstructionIterator it = currentProgram.getListing().getInstructions(true);
            while (it.hasNext() && !monitor.isCancelled()) {
                Instruction ins = it.next();
                for (Reference r : ins.getReferencesFrom()) {
                    if (!r.getReferenceType().isCall() && !r.getReferenceType().isJump()) {
                        continue;
                    }
                    llamadas++;
                    Address to = r.getToAddress();
                    if (to == null || !to.getAddressSpace().equals(esp)) continue;
                    if (currentProgram.getMemory().getBlock(to) == null) continue;
                    if (currentProgram.getFunctionManager().getFunctionAt(to) != null) continue;
                    if (intentadas.contains(to)) continue;
                    pendientes.add(to);
                }
            }
            if (pendientes.isEmpty()) {
                println("pasada " + pasada + ": " + llamadas
                        + " referencias de llamada/salto, sin destinos nuevos");
                break;
            }
            println("pasada " + pasada + ": " + llamadas + " referencias, "
                    + pendientes.size() + " destinos nuevos");
            int nuevas = 0;
            for (Address a : pendientes) {
                if (monitor.isCancelled()) break;
                intentadas.add(a);
                if (currentProgram.getListing().getInstructionAt(a) == null) {
                    dis.disassemble(a, null, true);
                }
                try {
                    createFunction(a, null);
                    nuevas++;
                } catch (Exception e) {
                    // solapamiento con una funcion existente
                }
            }
            println("  funciones nuevas: " + nuevas);
            funciones += nuevas;
        }

        int nIns = 0;
        InstructionIterator it = currentProgram.getListing().getInstructions(true);
        while (it.hasNext() && !monitor.isCancelled()) {
            it.next();
            nIns++;
        }
        println("total funciones  : " + currentProgram.getFunctionManager().getFunctionCount());
        println("total instrucciones: " + nIns);
    }
}
