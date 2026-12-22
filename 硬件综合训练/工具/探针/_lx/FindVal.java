import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import com.cburch.logisim.proj.*;
import java.io.File;
import java.util.*;

/**
 * 逐拍扫描所有隧道网，报告目标值首次出现在哪个 tick 哪个网上；同时逐拍打印关键对齐标签。
 * 用法: FindVal <circ> <maxTick> <key> <targetHex>
 */
public class FindVal {
    static String vs(CircuitState s, Location loc) {
        Value v = s.getValue(loc);
        if (v == null) return "null";
        if (v.isErrorValue()) return "ERROR";
        if (v.isUnknown()) return "UNKNOWN";
        if (v.getWidth() == 1) return String.valueOf(v.toIntValue());
        return String.format("0x%X", v.toIntValue() & 0xFFFFFFFFL);
    }
    static Long iv(CircuitState s, Location loc) {
        Value v = s.getValue(loc);
        if (v == null || v.isErrorValue() || v.isUnknown()) return null;
        return (long) v.toIntValue();
    }
    public static void main(String[] args) throws Exception {
        LogisimFile lf = LogisimFile.load(new File(args[0]), new Loader(null));
        int maxTick = Integer.parseInt(args[1]);
        String key = args[2];
        long target = Long.parseLong(args[3].replace("0x", ""), 16) & 0xFFFFFFFFL;
        String sub;
        switch (key) {
            case "bubble": sub = "\u6c14\u6ce1"; break;
            case "single": sub = "\u5355\u5468\u671f"; break;
            case "ideal":  sub = "\u7406\u60f3"; break;
            default:       sub = "\u91cd\u5b9a\u5411"; break;
        }
        Circuit c = null;
        for (Circuit cc : lf.getCircuits()) if (cc.getName().contains(sub)) { c = cc; break; }
        if (c == null) { System.out.println("circuit not found: " + key); return; }

        Map<String, Location> labLoc = new TreeMap<>();
        for (Component comp : c.getNonWires()) {
            if (!comp.getFactory().getName().equals("Tunnel")) continue;
            String lab = null;
            for (Attribute<?> a : comp.getAttributeSet().getAttributes())
                if (a.getName().equals("label")) lab = String.valueOf(comp.getAttributeSet().getValue(a));
            if (lab != null && !lab.isEmpty()) labLoc.putIfAbsent(lab, comp.getLocation());
        }
        System.out.println("target=0x" + Long.toHexString(target) + " tunnels=" + labLoc.size());

        String[] align = {"EX.IR","MEM.IR","WB.IR","IF.PC","EXMEM_ALUOUT","RDin","R1FOWARD","R2FOWARD","ALUR1","ALUR2","aluresult","halt"};
        Project proj = new Project(lf);
        CircuitState st = proj.getCircuitState(c);
        Propagator prop = st.getPropagator();
        prop.propagate();

        Location haltLoc = labLoc.get("halt");
        for (int t = 1; t <= maxTick; t++) {
            prop.tick();
            prop.propagate();
            StringBuilder sb = new StringBuilder();
            for (Map.Entry<String, Location> e : labLoc.entrySet()) {
                Long v = iv(st, e.getValue());
                if (v != null && (v & 0xFFFFFFFFL) == target)
                    sb.append("  [HIT] t=" + t + " " + e.getKey() + " = 0x" + Long.toHexString(v) + " @(" + e.getValue().getX() + "," + e.getValue().getY() + ")\n");
            }
            if (sb.length() > 0) System.out.print(sb);
            StringBuilder al = new StringBuilder("t=" + t + ":");
            for (String lab : align) {
                Location loc = labLoc.get(lab);
                if (loc != null) al.append(" " + lab + "=" + vs(st, loc));
            }
            System.out.println(al);
            if (haltLoc != null && iv(st, haltLoc) != null && iv(st, haltLoc) == 1) { System.out.println("HALT at t=" + t); break; }
        }
        System.exit(0);
    }
}
