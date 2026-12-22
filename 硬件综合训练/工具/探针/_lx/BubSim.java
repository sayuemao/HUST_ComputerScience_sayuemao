import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.std.memory.*;
import com.cburch.logisim.data.*;
import com.cburch.logisim.proj.*;
import com.cburch.logisim.instance.*;
import java.io.File;
import java.lang.reflect.Method;
import java.nio.file.*;
import java.util.*;

/** 可选电路(按序号)的流水线仿真器；序号避免中文名的命令行编码问题。
 *  args: <circ> <hex> <circIdx> <maxCycles> [name,x,y ...]
 */
public class BubSim {
    static String vs(CircuitState s, int x, int y) {
        Value v = s.getValue(Location.create(x, y));
        if (v == null) return "null";
        if (v.isErrorValue()) return "ERR";
        if (v.isUnknown()) return "??";
        if (v.getWidth() == 1) return String.valueOf(v.toIntValue());
        return String.format("0x%08X", v.toIntValue() & 0xFFFFFFFFL);
    }

    static void loadHex(Circuit c, String hexPath) throws Exception {
        Component rom = null;
        for (Component comp : c.getComponents()) {
            String fn = comp.getFactory().getClass().getName();
            if (fn.endsWith(".Rom")) { rom = comp; break; }
        }
        if (rom == null) { System.out.println("ROM not found!"); System.exit(2); }
        Object mc = rom.getAttributeSet().getValue(Rom.CONTENTS_ATTR);
        // 必须先清空：气泡/理想电路 ROM 常残留旧预装程序，否则会接着跑垃圾指令
        try {
            Method clr = mc.getClass().getMethod("clear");
            clr.setAccessible(true);
            clr.invoke(mc);
        } catch (NoSuchMethodException e) {
            System.out.println("# warn: MemContents.clear() not found");
        }
        Method setM = mc.getClass().getMethod("set", long.class, int.class);
        setM.setAccessible(true);
        int addr = 0;
        for (String line : Files.readAllLines(Paths.get(hexPath))) {
            line = line.trim();
            if (line.isEmpty() || line.startsWith("v2.0")) continue;
            for (String tok : line.split("\\s+")) {
                if (tok.isEmpty()) continue;
                int val = (int) Long.parseLong(tok.replace("0x", ""), 16);
                setM.invoke(mc, (long) addr, val);
                addr++;
            }
        }
        System.out.println("# loaded " + addr + " words into ROM");
    }

    public static void main(String[] args) throws Exception {
        File src = new File(args[0]);
        String hexPath = args[1];
        int idx = Integer.parseInt(args[2]);
        int maxCycle = Integer.parseInt(args[3]);
        LinkedHashMap<String, int[]> pins = new LinkedHashMap<String, int[]>();
        for (int i = 4; i < args.length; i++) {
            String[] p = args[i].split(",");
            pins.put(p[0], new int[]{Integer.parseInt(p[1]), Integer.parseInt(p[2])});
        }
        Loader loader = new Loader(null);
        LogisimFile lf = LogisimFile.load(src, loader);
        ArrayList<Circuit> cs = new ArrayList<Circuit>();
        int k = 0;
        for (Circuit cc : lf.getCircuits()) {
            System.out.println("CIRC " + k + " " + cc.getComponents().size());
            cs.add(cc); k++;
        }
        if (idx < 0 || idx >= cs.size()) {
            System.out.println("# idx out of range, total=" + cs.size());
            System.exit(1);
        }
        Circuit c = cs.get(idx);
        Project proj = new Project(lf);
        CircuitState st = proj.getCircuitState(c);
        Propagator prop = st.getPropagator();
        prop.propagate();
        loadHex(c, hexPath);
        prop.propagate();

        StringBuilder hdr = new StringBuilder("cyc");
        for (String n : pins.keySet()) hdr.append("\t").append(n);
        System.out.println(hdr);
        for (int t = 1; t <= maxCycle; t++) {
            prop.tick();
            prop.propagate();
            StringBuilder row = new StringBuilder(String.valueOf(t));
            for (int[] p : pins.values()) row.append("\t").append(vs(st, p[0], p[1]));
            System.out.println(row);
        }
        System.exit(0);
    }
}
