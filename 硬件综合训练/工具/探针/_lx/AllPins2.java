import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import java.io.File;
import java.io.PrintWriter;
import java.util.*;

/** 用法: AllPins2 <circ> <circuitNameSubstr> <out.txt>
 *  把指定电路(名字包含 substr 的第一个)所有元件引脚 dump 出来。 */
public class AllPins2 {
    public static void main(String[] args) throws Exception {
        LogisimFile lf = LogisimFile.load(new File(args[0]), new Loader(null));
        String sub = args[1];
        Circuit c = null;
        for (Circuit cc : lf.getCircuits()) if (cc.getName().contains(sub)) { c = cc; break; }
        if (c == null) { System.out.println("circuit not found: " + sub); return; }
        PrintWriter pw = new PrintWriter(args[2], "UTF-8");
        int npin = 0;
        for (Component comp : c.getNonWires()) {
            String fn = comp.getFactory().getName();
            int cx = comp.getLocation().getX(), cy = comp.getLocation().getY();
            int idx = 0;
            for (EndData e : comp.getEnds()) {
                int ex = e.getLocation().getX(), ey = e.getLocation().getY();
                String d = e.isOutput() ? "o" : "i";
                pw.println(fn + " @(" + cx + "," + cy + "): P" + idx + d + "=(" + ex + "," + ey + ")");
                npin++; idx++;
            }
        }
        pw.close();
        System.out.println("circuit=" + c.getName() + " dumped pins=" + npin + " -> " + args[2]);
    }
}
