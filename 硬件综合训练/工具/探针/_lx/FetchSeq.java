import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import com.cburch.logisim.proj.*;
import java.io.File;
import java.io.PrintWriter;
import java.util.*;

/**
 * FetchSeq <circ> <maxTick> <key> <out>
 * 逐拍记录 IF.PC / ID.PC / ID.IR / pause，用于重建"取指序列"并找误取深度>=2 的分支/跳转。
 */
public class FetchSeq {
    static Integer iv(CircuitState s, Location loc) {
        Value v = s.getValue(loc);
        if (v == null || v.isErrorValue() || v.isUnknown()) return null;
        return v.toIntValue();
    }
    public static void main(String[] args) throws Exception {
        LogisimFile lf = LogisimFile.load(new File(args[0]), new Loader(null));
        int maxTick = Integer.parseInt(args[1]);
        String key = args.length > 2 ? args[2] : "redir";
        PrintWriter pw = new PrintWriter(args.length > 3 ? args[3] : "_fetchseq.txt", "UTF-8");
        String sub; switch (key) {
            case "bubble": sub = "\u6c14\u6ce1"; break;
            case "ideal":  sub = "\u7406\u60f3"; break;
            default:       sub = "\u91cd\u5b9a\u5411"; break;
        }
        Circuit c = null;
        for (Circuit cc : lf.getCircuits()) if (cc.getName().contains(sub)) { c = cc; break; }
        Map<String, Location> lab = new LinkedHashMap<>();
        for (Component comp : c.getNonWires()) {
            if (!comp.getFactory().getName().equals("Tunnel")) continue;
            String s = null;
            for (Attribute<?> a : comp.getAttributeSet().getAttributes())
                if (a.getName().equals("label")) s = String.valueOf(comp.getAttributeSet().getValue(a));
            if (s != null && !s.isEmpty()) lab.putIfAbsent(s, comp.getLocation());
        }
        Project proj = new Project(lf);
        CircuitState st = proj.getCircuitState(c);
        Propagator prop = st.getPropagator();
        prop.propagate();
        Location pcL = lab.get("IF.PC"), paL = lab.get("pause"), hL = lab.get("halt"),
                 idpcL = lab.get("ID.PC"), idirL = lab.get("ID.IR"),
                 jl = lab.get("JAL"), jrl = lab.get("JALR"), brL = lab.get("B"), brk = lab.get("Branch");
        pw.println("cyc\tIF.PC\tID.PC\tID.IR\tpause\tB\tJAL\tJALR\tBranch");
        for (int t = 1; t <= maxTick; t++) {
            prop.tick(); prop.propagate();
            if (t % 2 == 0) {
                pw.printf("%d\t%x\t%x\t%x\t%d\t%d\t%d\t%d\t%d%n", t / 2,
                        nz(iv(st, pcL)), nz(iv(st, idpcL)), nz(iv(st, idirL)),
                        nz(iv(st, paL)), nz(iv(st, brL)), nz(iv(st, jl)), nz(iv(st, jrl)), nz(iv(st, brk)));
                Integer h = iv(st, hL);
                if (h != null && h == 1) break;
            }
        }
        pw.close();
        System.out.println("written " + (args.length > 3 ? args[3] : "_fetchseq.txt"));
        System.exit(0);
    }
    static int nz(Integer i) { return i == null ? -1 : i; }
}
