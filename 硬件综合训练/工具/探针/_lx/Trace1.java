import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import com.cburch.logisim.proj.*;
import java.io.File;
import java.util.*;

/**
 * Per-tick trace of selected tunnel labels.
 * usage: Trace1 <circ> <maxTick> [key]
 */
public class Trace1 {
    static String vs(CircuitState s, Location loc) {
        if (loc == null) return "-";
        Value v = s.getValue(loc);
        if (v == null) return "null";
        if (v.isErrorValue()) return "ERR";
        if (v.isUnknown()) return "UNK";
        if (v.getWidth() == 1) return String.valueOf(v.toIntValue());
        return String.format("%X", v.toIntValue() & 0xFFFFFFFFL);
    }

    public static void main(String[] args) throws Exception {
        LogisimFile lf = LogisimFile.load(new File(args[0]), new Loader(null));
        int maxTick = Integer.parseInt(args[1]);
        String key = args.length > 2 ? args[2] : "redir";
        String sub;
        switch (key) {
            case "bubble": sub = "\u6c14\u6ce1"; break;
            case "single": sub = "\u5355\u5468\u671f"; break;
            case "ideal":  sub = "\u7406\u60f3"; break;
            default:       sub = "\u91cd\u5b9a\u5411"; break;
        }
        Circuit c = null;
        for (Circuit cc : lf.getCircuits()) if (cc.getName().contains(sub)) { c = cc; break; }
        if (c == null) { System.out.println("circuit not found"); return; }

        Map<String, Location> labLoc = new HashMap<>();
        for (Component comp : c.getNonWires()) {
            if (!comp.getFactory().getName().equals("Tunnel")) continue;
            String lab = null;
            for (Attribute<?> a : comp.getAttributeSet().getAttributes())
                if (a.getName().equals("label")) lab = String.valueOf(comp.getAttributeSet().getValue(a));
            if (lab != null && !lab.isEmpty()) labLoc.putIfAbsent(lab, comp.getLocation());
        }

        String cyc = "\u603b\u5468\u671f\u6570";
        String[] labels = {"IF.PC", "ID.PC", "EX.PC", "MEM.PC", "WB.PC", "IF.IR", "ID.IR",
                           "EX.IR", "MEM.IR", "R1FOWARD", "R2FOWARD", "LOADUSE", "EX.RegWrite",
                           "MEM.RegWrite", "EX.WriteReg", "MEM.WriteReg", "W#", "aluresult",
                           "EXMEM_ALUOUT", "ALUR1", "ALUR2", "ALUSRCC", "IMMDBG", "halt", "pause", cyc, "Branch", "jal", "jalr", "JALR"};
        System.out.print("tick");
        for (String L : labels) System.out.print("\t" + L);
        System.out.println();

        Project proj = new Project(lf);
        CircuitState st = proj.getCircuitState(c);
        Propagator prop = st.getPropagator();
        prop.propagate();
        for (int t = 0; t <= maxTick; t++) {
            if (t > 0) { prop.tick(); prop.propagate(); }
            System.out.print(t);
            for (String L : labels) {
                Location l = labLoc.get(L);
                System.out.print("\t" + (l == null ? "-" : vs(st, l)));
            }
            System.out.println();
        }
        System.exit(0);
    }
}
