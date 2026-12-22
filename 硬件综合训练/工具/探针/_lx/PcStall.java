import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import com.cburch.logisim.proj.*;
import java.io.File;
import java.util.*;

/**
 * PcStall <circ> <maxTick> <key>
 * 统计：①PC(IF.PC) 不变的"停拍"次数 ②pause=1 的拍数 ③两者不一致的拍（隐藏多拍的说明）
 * 每 2 个 tick = 1 个时钟周期。
 */
public class PcStall {
    static Integer iv(CircuitState s, Location loc) {
        Value v = s.getValue(loc);
        if (v == null || v.isErrorValue() || v.isUnknown()) return null;
        return v.toIntValue();
    }
    public static void main(String[] args) throws Exception {
        LogisimFile lf = LogisimFile.load(new File(args[0]), new Loader(null));
        int maxTick = Integer.parseInt(args[1]);
        String key = args.length > 2 ? args[2] : "redir";
        String sub; switch (key) {
            case "bubble": sub = "\u6c14\u6ce1"; break;
            case "single": sub = "\u5355\u5468\u671f"; break;
            case "ideal":  sub = "\u7406\u60f3"; break;
            default:       sub = "\u91cd\u5b9a\u5411"; break;
        }
        Circuit c = null;
        for (Circuit cc : lf.getCircuits()) if (cc.getName().contains(sub)) { c = cc; break; }
        if (c == null) { System.out.println("not found"); return; }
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
                 idpcL = lab.get("ID.PC"), idirL = lab.get("ID.IR"), exL = lab.get("EX.PC");

        int stalledCycles = 0, pauseCycles = 0, halted = -1;
        Integer prevPC = null, prevPause = null;
        List<String> odd = new ArrayList<>();
        int tick = 0;
        for (int t = 1; t <= maxTick; t++) {
            prop.tick(); prop.propagate();
            if (t % 2 == 0) {   // 每个时钟周期的后半拍采样
                Integer pc = iv(st, pcL), pa = iv(st, paL);
                if (prevPC != null && pc != null && pc.equals(prevPC)) stalledCycles++;
                if (pa != null && pa == 1) pauseCycles++;
                if (prevPC != null && pc != null && pc.equals(prevPC) && (pa == null || pa == 0))
                    odd.add("cyc=" + (t / 2) + " PC=0x" + Integer.toHexString(pc)
                            + " ID.PC=0x" + Integer.toHexString(iv(st, idpcL) == null ? -1 : iv(st, idpcL))
                            + " ID.IR=0x" + Integer.toHexString(iv(st, idirL) == null ? -1 : iv(st, idirL))
                            + " EX.PC=0x" + Integer.toHexString(iv(st, exL) == null ? -1 : iv(st, exL)));
                prevPC = pc;
            }
            Integer h = iv(st, hL);
            if (h != null && h == 1) { halted = t; break; }
        }
        System.out.println("haltedTick=" + halted + "  cycles=" + (halted / 2));
        System.out.println("stalledCycles(PC 未变) = " + stalledCycles);
        System.out.println("pauseCycles  (pause=1) = " + pauseCycles);
        System.out.println("delta = " + (stalledCycles - pauseCycles));
        System.out.println("--- 停住但 pause=0 的周期 (" + odd.size() + ") ---");
        for (String s : odd) System.out.println("   " + s);
        System.exit(0);
    }
}
