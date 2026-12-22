import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import com.cburch.logisim.proj.*;
import com.cburch.logisim.std.memory.*;
import java.io.File;
import java.lang.reflect.Method;
import java.nio.file.*;
import java.util.*;

/** T7Diag <circ> <nameKw> <hex|-> [ticks] [w1,w2,...] */
public class T7Diag {
    static String vs(CircuitState s, Location loc) {
        if (loc == null) return "-";
        Value v = s.getValue(loc);
        if (v == null) return "null";
        if (v.isErrorValue()) return "ERR";
        if (v.isUnknown()) return "UNK";
        if (v.getWidth() == 1) return String.valueOf(v.toIntValue());
        return String.format("%X", v.toIntValue() & 0xFFFFFFFFL);
    }

    public static void main(String[] a) throws Exception {
        LogisimFile lf = LogisimFile.load(new File(a[0]), new Loader(null));
        Circuit c = null;
        for (Circuit cc : lf.getCircuits()) if (cc.getName().contains(a[1])) { c = cc; break; }
        if (c == null) { System.out.println("not found"); return; }
        System.out.println("circuit=" + c.getName());
        if (a.length > 2 && !a[2].equals("-")) {
            Component rom = null;
            for (Component comp : c.getNonWires()) if (comp.getFactory().getClass().getName().endsWith(".Rom")) { rom = comp; break; }
            if (rom == null) System.out.println("# no ROM");
            else {
                Object mc = rom.getAttributeSet().getValue(Rom.CONTENTS_ATTR);
                try { Method clr = mc.getClass().getMethod("clear"); clr.setAccessible(true); clr.invoke(mc); } catch (NoSuchMethodException e) {}
                Method setM = mc.getClass().getMethod("set", long.class, int.class);
                setM.setAccessible(true);
                int ad = 0;
                for (String line : Files.readAllLines(Paths.get(a[2]))) {
                    line = line.trim();
                    if (line.isEmpty() || line.startsWith("v2.0")) continue;
                    for (String tok : line.split("\\s+")) {
                        if (tok.isEmpty()) continue;
                        setM.invoke(mc, (long) ad, (int) Long.parseLong(tok.replace("0x", ""), 16));
                        ad++;
                    }
                }
                System.out.println("# ROM words=" + ad);
            }
        }
        Map<String, Location> lab = new LinkedHashMap<String, Location>();
        for (Component comp : c.getNonWires()) {
            if (!comp.getFactory().getName().equals("Tunnel")) continue;
            String l = null;
            for (Attribute<?> at : comp.getAttributeSet().getAttributes())
                if (at.getName().equals("label")) l = String.valueOf(comp.getAttributeSet().getValue(at));
            if (l != null && !l.isEmpty()) lab.putIfAbsent(l, comp.getLocation());
        }
        System.out.println("# tunnels(" + lab.size() + "): " + lab.keySet());
        Project proj = new Project(lf);
        CircuitState st = proj.getCircuitState(c);
        Propagator prop = st.getPropagator();
        prop.propagate();
        int n = a.length > 3 ? Integer.parseInt(a[3]) : 60;
        String[] watch = a.length > 4 ? a[4].split(",")
                : new String[]{"halt", "PC", "IR", "总周期数", "LedData", "中断请求", "中断号", "URET", "IE", "INT"};
        System.out.println("tick " + String.join(" ", watch));
        for (int t = 1; t <= n; t++) {
            prop.tick();
            prop.propagate();
            StringBuilder sb = new StringBuilder(String.valueOf(t));
            for (String w : watch) {
                if (w.startsWith("@")) {
                    String[] xy = w.substring(1).split(":");
                    Location l = Location.create(Integer.parseInt(xy[0]), Integer.parseInt(xy[1]));
                    sb.append(" ").append(w).append("=").append(vs(st, l));
                } else sb.append(" ").append(w).append("=").append(vs(st, lab.get(w)));
            }
            System.out.println(sb);
        }
        System.exit(0);
    }
}