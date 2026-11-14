// Exporta simbolos, funciones, llamadas y cadenas de la ROM SNES ya analizada.
// Uso (desde analyzeHeadless):
//   -postScript ExportarSnes.java <carpeta_de_salida>
// Genera:
//   funciones.csv  entrada,nombre,tamano,convencion
//   simbolos.csv   direccion,nombre,tipo,espacio
//   llamadas.csv   desde,hasta (solo llamadas entre funciones)
//   cadenas.csv    direccion,texto
//   resumen.txt    conteos y metadatos del programa
//
// Las direcciones salen en hexadecimal de 24 bits (banco:offset) tal como las
// mapea el loader de ghidra-snes, que es el mismo espacio que usan las sondas
// de Mesen ($81:88A1 -> 8188a1).

//@category SNES

import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Data;
import ghidra.program.model.data.StringDataInstance;
import ghidra.program.model.listing.DataIterator;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.program.model.symbol.Symbol;
import ghidra.program.model.symbol.SymbolIterator;

import java.io.File;
import java.io.PrintWriter;
import java.util.HashSet;
import java.util.Set;

public class ExportarSnes extends GhidraScript {

    private static String esc(String s) {
        if (s == null) return "";
        return s.replace("\\", "\\\\").replace("\"", "\"\"");
    }

    private static String campo(String s) {
        return "\"" + esc(s) + "\"";
    }

    private String dir;

    private PrintWriter abrir(String nombre) throws Exception {
        return new PrintWriter(new File(dir, nombre), "UTF-8");
    }

    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        dir = (args != null && args.length > 0) ? args[0] : ".";
        File d = new File(dir);
        if (!d.exists() && !d.mkdirs()) {
            println("No pude crear " + dir);
            return;
        }

        long base = currentProgram.getImageBase().getOffset();

        int nFunc = 0;
        PrintWriter pf = abrir("funciones.csv");
        pf.println("entrada,nombre,tamano,convencion");
        FunctionIterator fi = currentProgram.getFunctionManager().getFunctions(true);
        while (fi.hasNext() && !monitor.isCancelled()) {
            Function f = fi.next();
            Address a = f.getEntryPoint();
            pf.println(String.format("%06x,%s,%d,%s",
                    a.getOffset(),
                    campo(f.getName()),
                    f.getBody().getNumAddresses(),
                    campo(f.getCallingConventionName())));
            nFunc++;
        }
        pf.close();

        int nSym = 0;
        PrintWriter ps = abrir("simbolos.csv");
        ps.println("direccion,nombre,tipo,espacio");
        SymbolIterator si = currentProgram.getSymbolTable().getAllSymbols(true);
        while (si.hasNext() && !monitor.isCancelled()) {
            Symbol s = si.next();
            ps.println(String.format("%06x,%s,%s,%s",
                    s.getAddress().getOffset(),
                    campo(s.getName()),
                    campo(s.getSymbolType().toString()),
                    campo(s.getAddress().getAddressSpace().getName())));
            nSym++;
        }
        ps.close();

        // Llamadas entre funciones.  Se deduplica para que el CSV sea usable
        // como grafo.
        int nCall = 0;
        PrintWriter pc = abrir("llamadas.csv");
        pc.println("desde,hasta");
        Set<String> vistas = new HashSet<>();
        fi = currentProgram.getFunctionManager().getFunctions(true);
        while (fi.hasNext() && !monitor.isCancelled()) {
            Function f = fi.next();
            long desde = f.getEntryPoint().getOffset();
            for (Function g : f.getCalledFunctions(monitor)) {
                long hasta = g.getEntryPoint().getOffset();
                String clave = desde + ":" + hasta;
                if (vistas.add(clave)) {
                    pc.println(String.format("%06x,%06x", desde, hasta));
                    nCall++;
                }
            }
        }
        pc.close();

        int nStr = 0;
        PrintWriter pst = abrir("cadenas.csv");
        pst.println("direccion,texto");
        DataIterator di = currentProgram.getListing().getDefinedData(true);
        while (di.hasNext() && !monitor.isCancelled() && nStr < 20000) {
            Data dato = di.next();
            if (StringDataInstance.isString(dato)) {
                StringDataInstance inst = StringDataInstance.getStringDataInstance(dato);
                if (inst != null) {
                    String v = inst.getStringValue();
                    if (v != null && v.length() >= 3) {
                        pst.println(String.format("%06x,%s",
                                dato.getAddress().getOffset(), campo(v)));
                        nStr++;
                    }
                }
            }
        }
        pst.close();

        PrintWriter pr = abrir("resumen.txt");
        pr.println("programa      = " + currentProgram.getName());
        pr.println("base          = " + Long.toHexString(base));
        pr.println("lenguaje      = " + currentProgram.getLanguageID());
        pr.println("compilador    = " + currentProgram.getCompilerSpec().getCompilerSpecID());
        pr.println("bloques       = " + currentProgram.getMemory().getNumAddressRanges());
        pr.println("funciones     = " + nFunc);
        pr.println("simbolos      = " + nSym);
        pr.println("llamadas      = " + nCall);
        pr.println("cadenas       = " + nStr);
        pr.close();

        println("Exportado en " + dir + ": " + nFunc + " funciones, "
                + nSym + " simbolos, " + nCall + " llamadas, " + nStr + " cadenas.");
    }
}
