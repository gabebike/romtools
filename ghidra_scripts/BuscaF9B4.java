// BuscaF9B4.java - Quien indexa la tabla de llamadas del arbitro $00:F9B4.
//
// La tabla ($00:F9B4, HALLAZGOS seccion 2) tiene 27 llamadas; el indice que
// la indexa vive en una variable de WRAM que todavia no esta localizada
// (el force-probe no la hallo).  Este script imprime:
//   1) las referencias del analizador hacia la direccion de la tabla
//      (localizada buscando la cadena "(LU" del banco 00), y
//   2) todas las instrucciones con un operando de 16 bits $F9B4 o $79B4
//      (lo lineal LoROM del mismo banco), con su direccion.
// De ahi sale la rutina que lee la tabla, y ahi esta la variable.
//
// Uso:
//   analyzeHeadless <dir_proyecto> <proyecto> -process <prog> -noanalysis
//     -postScript BuscaF9B4.java
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSetView;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;

public class BuscaF9B4 extends GhidraScript {

	@Override
	public void run() throws Exception {
		println("=== BuscaF9B4: quien lee la tabla de llamadas ===");

		// 1) localizar la tabla: probar las direcciones candidatas de la
		// entrada 0 ("(LU  SERVICE ZONE") en todos los espacios del loader:
		// $00:F9B4 (banco SNES) y $0079B4 (lineal LoROM del archivo).
		Address tabla = null;
		Memory mem = currentProgram.getMemory();
		long[] cands = { 0x0079B4, 0x00F9B4, 0x8079B4, 0x80F9B4 };
		for (ghidra.program.model.address.AddressSpace sp :
				currentProgram.getAddressFactory().getAddressSpaces()) {
			for (long c : cands) {
				try {
					Address ad = sp.getAddress(c);
					if (!mem.contains(ad)) {
						continue;
					}
					StringBuilder s = new StringBuilder(24);
					for (int k = 0; k < 24; k++) {
						s.append((char) (mem.getByte(ad.add(k)) & 0xFF));
					}
					if (s.indexOf("SERVICE") >= 0) {
						println("TABLA en " + ad + "  [" + s + "]");
						if (tabla == null) {
							tabla = ad;
						}
					}
				}
				catch (Exception e) {
					// direccion no valida en ese espacio: se ignora
				}
			}
		}

		// 2) referencias del analizador hacia la tabla
		if (tabla != null) {
			ReferenceIterator it =
				currentProgram.getReferenceManager().getReferencesTo(tabla);
			int n = 0;
			while (it.hasNext()) {
				Reference r = it.next();
				Address from = r.getFromAddress();
				Instruction ins = currentProgram.getListing().getInstructionAt(from);
				String insStr = (ins != null)
					? (ins.getAddress() + "  " + ins.toString())
					: "(dato)";
				println(String.format("REF %s -> %s  tipo=%s  %s",
					from, r.getToAddress(), r.getReferenceType(), insStr));
				n++;
			}
			println("referencias a la tabla: " + n);
		}
		else {
			println("TABLA no localizada por cadena");
		}

		// 3) instrucciones con operando $F9B4 o $79B4 (lineal LoROM)
		int m = 0;
		InstructionIterator ii = currentProgram.getListing().getInstructions(true);
		while (ii.hasNext()) {
			Instruction ins = ii.next();
			byte[] b = ins.getBytes();
			for (int i = 0; i + 1 < b.length; i++) {
				int v = (b[i] & 0xFF) | ((b[i + 1] & 0xFF) << 8);
				if (v == 0xF9B4 || v == 0x79B4) {
					println(String.format("OPRND %s  %s  (byte %d de %d)",
						ins.getAddress(), ins.toString(), i, b.length));
					m++;
					break;
				}
			}
		}
		println("instrucciones con operando $F9B4/$79B4: " + m);
	}
}
