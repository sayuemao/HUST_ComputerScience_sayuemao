import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.std.memory.*;
import com.cburch.logisim.data.*;
import com.cburch.logisim.proj.*;
import java.io.File;
import java.lang.reflect.Method;
import java.nio.file.*;
import java.util.*;

/** Load hex into ROM then trace IF.PC/ID.PC/ID.IR/B per tick (for L3-vs-L6 diffing). */
public class XTraceB {
    static int iv(CircuitState s, Location loc) {
        if (loc == null) return -1;
        Value v = s.getValue(loc);
        if (v == null || v.isErrorValue() || v.isUnknown()) return -2;
        return v.toIntValue();
    }
    static String opname(int op) {
        switch (op) {
            case 0x37: return "LUI"; case 0x17: return "AUIPC";
            case 0x6F: return "JAL"; case 0x67: return "JALR";
            case 0x63: return "BR"; case 0x03: return "LOAD";
            case 0x23: return "STORE"; case 0x13: return "OP-IMM";
            case 0x33: return "OP"; case 0x73: return "SYSTEM";
            default: return "?";
        }
    }
    static void loadHex(Circuit c, String hexPath) throws Exception {
        Component rom = null;
        for (Component comp : c.getNonWires())
            if (comp.getFactory().getClass().getName().endsWith(".Rom")) { rom = comp; break; }
        if (rom == null) { System.out.println("# ROM not found"); return; }
        Object mc = rom.getAttributeSet().getValue(Rom.CONTENTS_ATTR);
        try { Method clr = mc.getClass().getMethod("clear"); clr.setAccessible(true); clr.invoke(mc); }
        catch (NoSuchMethodException e) {}
        Method setM = mc.getClass().getMethod("set", long.class, int.class);
        setM.setAccessible(true);
        int addr = 0;
        for (String line : Files.readAllLines(Paths.get(hexPath))) {
            line = line.trim();
            if (line.isEmpty() || line.startsWith("v2.0")) continue;
            for (String tok : line.split("\\s+")) {
                if (tok.isEmpty()) continue;
                int val = (int) Long.parseLong(tok.replace("0x", ""), 16);
                setM.invoke(mc, (long) addr, val); addr++;
            }
        }
    }
    public static void main(String[] a) throws Exception {
        File src = new File(a[0]);
        String hexPath = a[1];
        int maxTick = Integer.parseInt(a[2]);
        LogisimFile lf = LogisimFile.load(src, new Loader(null));
        Circuit c = null;
        for (Circuit cc : lf.getCircuits()) if (cc.getName().contains("\u6c14\u6ce1")) { c = cc; break; }
        if (c == null) { System.out.println("circuit not found"); return; }
        Map<String, Location> lab = new TreeMap<>();
        for (Component comp : c.getNonWires()) {
            if (!comp.getFactory().getName().equals("Tunnel")) continue;
            String l2 = null;
            for (Attribute<?> at : comp.getAttributeSet().getAttributes())
                if (at.getName().equals("label")) l2 = String.valueOf(comp.getAttributeSet().getValue(at));
            if (l2 != null && !l2.isEmpty()) lab.putIfAbsent(l2, comp.getLocation());
        }
        loadHex(c, hexPath);
        Project proj = new Project(lf);
        CircuitState st = proj.getCircuitState(c);
        Propagator prop = st.getPropagator();
        prop.propagate();
        for (int t = 1; t <= maxTick; t++) {
            prop.tick(); prop.propagate();
            int idir = Math.max(0, iv(st, lab.get("ID.IR")));
            int idpc = Math.max(0, iv(st, lab.get("ID.PC")));
            int ifpc = Math.max(0, iv(st, lab.get("IF.PC")));
            int b = iv(st, lab.get("B"));
            int exc = iv(st, lab.get("EX.PC"));
            int exbr = iv(st, lab.get("EXBR"));
            int exop = iv(st, lab.get("EXOP"));
            int exir = iv(st, lab.get("EX.IR"));
            int jalS = iv(st, lab.get("JAL"));
            int jalT = iv(st, lab.get("jal"));
            int bimm = iv(st, lab.get("BR_IMM"));
            int bt = iv(st, lab.get("b"));
            int breq = iv(st, lab.get("BR_EQ"));
            int brr1 = iv(st, lab.get("BR_R1"));
            int a1 = iv(st, lab.get("BR_A1"));
            int a2 = iv(st, lab.get("BR_A2"));
            int a3 = iv(st, lab.get("BR_A3"));
            int wsh = iv(st, lab.get("W#"));
            int rdin = iv(st, lab.get("RDin"));
            if (true)
                System.out.printf("t=%-4d IF.PC=0x%-6X ID.PC=0x%-6X ID.IR=0x%08X(%s) B=%d EX.PC=0x%X EXBR=%d EXIR=0x%X EXOP=0x%X JAL=%d jal=0x%X W#=%d RDin=0x%X BR_R1=0x%X A1=%d A2=%d A3=%d%n",
                    t, ifpc, idpc, idir, opname(idir & 0x7F), b, exc, exbr, exir, exop, jalS, jalT, wsh, rdin, brr1, a1, a2, a3);
        }
        System.exit(0);
    }
}
