import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import com.cburch.logisim.proj.*;
import java.io.File;
import java.util.*;

/** T8Err <circ> <电路名关键字> [tick]  —— 打印该电路里 ERROR(冲突/多驱动) 与 UNKNOWN(悬空) 的坐标 */
public class T8Err {
    static TreeSet<String> errs = new TreeSet<>();
    static TreeSet<String> unks = new TreeSet<>();

    public static void main(String[] a) throws Exception {
        LogisimFile lf = LogisimFile.load(new File(a[0]), new Loader(null));
        Circuit main = null;
        for (Circuit cc : lf.getCircuits()) if (cc.getName().contains(a[1])) { main = cc; break; }
        if (main == null) { System.out.println("circuit not found: " + a[1]); return; }
        System.out.println("circuit = " + main.getName());
        Project proj = new Project(lf);
        CircuitState st = proj.getCircuitState(main);
        Propagator prop = st.getPropagator();
        prop.propagate();
        int ticks = a.length > 2 ? Integer.parseInt(a[2]) : 0;
        for (int t = 0; t < ticks; t++) { prop.tick(); prop.propagate(); }

        for (Wire w : main.getWires()) {
            Location p = w.getEnd0(), q = w.getEnd1();
            if (p.getX() == q.getX()) {
                int lo = Math.min(p.getY(), q.getY()), hi = Math.max(p.getY(), q.getY());
                for (int y = lo; y <= hi; y += 10) ck(st, p.getX(), y);
            } else if (p.getY() == q.getY()) {
                int lo = Math.min(p.getX(), q.getX()), hi = Math.max(p.getX(), q.getX());
                for (int x = lo; x <= hi; x += 10) ck(st, x, p.getY());
            }
        }
        for (Component c : main.getNonWires())
            for (EndData e : c.getEnds()) ck(st, e.getLocation().getX(), e.getLocation().getY());

        System.out.println("ticks=" + ticks + "  ERROR(冲突/多驱动)=" + errs.size() + "  UNKNOWN(悬空)=" + unks.size());
        for (String s : errs) System.out.println("   ERR " + s);
        int n = 0;
        for (String s : unks) { if (n++ < 40) System.out.println("   UNK " + s); }
        if (unks.size() > 40) System.out.println("   ... +" + (unks.size() - 40) + " UNK");
        System.exit(0);
    }

    static void ck(CircuitState st, int x, int y) {
        Value v = st.getValue(Location.create(x, y));
        if (v == null) return;
        if (v.isErrorValue()) errs.add("(" + x + "," + y + ")");
        else if (v.isUnknown()) unks.add("(" + x + "," + y + ")");
    }
}