import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import java.io.*;
public class DumpAll extends GhidraScript {
  public void run() throws Exception {
    String out = getScriptArgs()[0];
    DecompInterface d = new DecompInterface(); d.openProgram(currentProgram);
    PrintWriter c = new PrintWriter(out + "/h7.c"), a = new PrintWriter(out + "/h7.asm"), f = new PrintWriter(out + "/functions.txt");
    for (Function fn : currentProgram.getFunctionManager().getFunctions(true)) {
      f.println(fn.getEntryPoint() + " " + fn.getBody().getNumAddresses() + " " + fn.getName());
      DecompileResults r = d.decompileFunction(fn, 120, monitor);
      c.println("// ==== " + fn.getEntryPoint() + " size " + fn.getBody().getNumAddresses());
      c.println(r.decompileCompleted() ? r.getDecompiledFunction().getC() : "// FAILED " + r.getErrorMessage());
    }
    for (Instruction i : currentProgram.getListing().getInstructions(true)) {
      Function fn = getFunctionAt(i.getAddress());
      if (fn != null) a.println("\n; ==== " + fn.getName());
      a.println(i.getAddress() + "  " + i);
    }
    c.close(); a.close(); f.close();
  }
}
