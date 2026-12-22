import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import com.cburch.logisim.instance.*;
import java.io.File;

/**
 * 通用端口几何探针:
 *   java EndDump <file.circ> <电路名子串> x1,y1 x2,y2 ...
 * 打印这些坐标处元件的真实端口 (Logisim 自己算出来的 EndData)
 */
public class EndDump {
    public static void main(String[] a) throws Exception {
        LogisimFile lf = LogisimFile.load(new File(a[0]), new Loader(null));
        String want = a[1];
        Circuit c = null;
        for (Circuit cc : lf.getCircuits())
            if (cc.getName().contains(want)) { c = cc; break; }
        if (c == null) { System.out.println("(circuit not found: " + want + ")"); System.exit(1); }

        System.out.println("### circuit = " + c.getName());
        for (int k = 2; k < a.length; k++) {
            String[] p = a[k].split(",");
            Location w = Location.create(Integer.parseInt(p[0]), Integer.parseInt(p[1]));
            boolean found = false;
            for (Component comp : c.getNonWires()) {
                if (!comp.getLocation().equals(w)) continue;
                found = true;
                System.out.println("--- " + comp.getFactory().getName() + " @ " + comp.getLocation());
                AttributeSet as = comp.getAttributeSet();
                StringBuilder sb = new StringBuilder();
                for (Attribute<?> at : as.getAttributes()) {
                    Object v = as.getValue(at);
                    sb.append(at.getName()).append("=").append(v).append("  ");
                }
                System.out.println("    attrs: " + sb);
                for (EndData e : comp.getEnds())
                    System.out.println("    " + (e.isOutput() ? "OUT" : "IN ")
                            + " @" + e.getLocation()
                            + "  width=" + e.getWidth().getWidth());
            }
            if (!found) System.out.println("--- (no component at " + w + ")");
        }
        System.exit(0);
    }
}
