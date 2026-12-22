import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import com.cburch.logisim.proj.*;
import java.io.File;
import java.util.*;

/**
 * 仿真指定电路并把所有 Tunnel 标签的当前值打印出来（用于读 总周期/LED/halt 等）。
 * 用法: DumpNets <circ> <maxTick> [keyword:redir|bubble|single|ideal]
 */
public class DumpNets {
    static String vs(CircuitState s, Location loc) {
        Value v = s.getValue(loc);
        if (v == null) return "null";
        if (v.isErrorValue()) return "ERROR";
        if (v.isUnknown()) return "UNKNOWN";
        if (v.getWidth() == 1) return String.valueOf(v.toIntValue());
        return String.format("0x%X", v.toIntValue() & 0xFFFFFFFFL);
    }
    static int iv(CircuitState s, Location loc) {
        Value v = s.getValue(loc);
        if (v == null || v.isErrorValue() || v.isUnknown()) return -1;
        return v.toIntValue();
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
            case "dynamic": sub = "\u52a8\u6001\u9884\u6d4b"; break;
            case "pipeint": sub = "\u6d41\u6c34\u7ebf\u4e2d\u65ad"; break;
            default:       sub = "\u91cd\u5b9a\u5411"; break;
        }
        Circuit c = null;
        for (Circuit cc : lf.getCircuits()) if (cc.getName().contains(sub)) { c = cc; break; }
        if (c == null) { System.out.println("circuit not found: " + key); return; }

        // label -> location
        Map<String, Location> labLoc = new TreeMap<>();
        for (Component comp : c.getNonWires()) {
            if (!comp.getFactory().getName().equals("Tunnel")) continue;
            String lab = null;
            for (Attribute<?> a : comp.getAttributeSet().getAttributes())
                if (a.getName().equals("label")) lab = String.valueOf(comp.getAttributeSet().getValue(a));
            if (lab != null && !lab.isEmpty()) labLoc.putIfAbsent(lab, comp.getLocation());
        }
        System.out.println("circuit=" + c.getName() + "  tunnels=" + labLoc.size());

        Project proj = new Project(lf);
        CircuitState st = proj.getCircuitState(c);
        Propagator prop = st.getPropagator();
        prop.propagate();

        Location haltLoc = labLoc.get("halt");
        int halted = -1;
        for (int t = 1; t <= maxTick; t++) {
            prop.tick();
            prop.propagate();
            if (haltLoc != null && iv(st, haltLoc) == 1) { halted = t; break; }
        }
        System.out.println("halted at tick=" + halted + " (cycles~" + (halted > 0 ? halted/2 : -1) + ")");
        System.out.println("--- tunnel values ---");
        for (Map.Entry<String, Location> e : labLoc.entrySet()) {
            System.out.println("  " + e.getKey() + " = " + vs(st, e.getValue()) + "   @(" + e.getValue().getX() + "," + e.getValue().getY() + ")");
        }
        System.exit(0);
    }
}
