import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import com.cburch.logisim.proj.*;
import java.io.File;
import java.util.*;

/**
 * At a given tick, print every Tunnel whose value matches a wanted hex.
 * usage: MatchTick <circ> <tick> <key:bubble|redir|single|ideal> <hex>
 */
public class MatchTick {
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
        int tick = Integer.parseInt(args[1]);
        String key = args.length > 2 ? args[2] : "bubble";
        String want = args.length > 3 ? args[3].toUpperCase().replace("0X", "") : "430004";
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

        List<String[]> tuns = new ArrayList<>();
        for (Component comp : c.getNonWires()) {
            if (!comp.getFactory().getName().equals("Tunnel")) continue;
            String lab = null;
            for (Attribute<?> a : comp.getAttributeSet().getAttributes())
                if (a.getName().equals("label")) lab = String.valueOf(comp.getAttributeSet().getValue(a));
            if (lab == null || lab.isEmpty()) continue;
            tuns.add(new String[]{lab, comp.getLocation().getX() + "," + comp.getLocation().getY()});
        }

        Project proj = new Project(lf);
        CircuitState st = proj.getCircuitState(c);
        Propagator prop = st.getPropagator();
        prop.propagate();
        for (int t = 1; t <= tick; t++) { prop.tick(); prop.propagate(); }
        System.out.println("tick=" + tick + " clock=" + (tick / 2) + " want=" + want);
        Set<String> seen = new HashSet<>();
        boolean all = want.equals("ALL");
        for (String[] t : tuns) {
            String[] xy = t[1].split(",");
            Location l = Location.create(Integer.parseInt(xy[0]), Integer.parseInt(xy[1]));
            String v = vs(st, l);
            if (all) {
                if (seen.add(t[0])) System.out.println("  " + t[0] + " @" + t[1] + " = " + v);
            } else if (v.equalsIgnoreCase(want)) {
                System.out.println("  MATCH " + t[0] + " @" + t[1] + " = " + v);
            }
        }
        System.exit(0);
    }
}
