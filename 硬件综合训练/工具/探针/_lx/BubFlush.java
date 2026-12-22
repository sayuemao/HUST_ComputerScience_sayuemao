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

public class BubFlush {
    static int iv(CircuitState s, Location loc) {
        if (loc == null) return -1;
        Value v = s.getValue(loc);
        if (v == null || v.isErrorValue() || v.isUnknown()) return -2;
        return v.toIntValue();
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
    static String op(int ir) { int o = ir & 0x7F;
        if (o==0x63) return "BR"; if (o==0x6F) return "JAL"; if (o==0x67) return "JALR";
        if (o==0x03) return "LD"; if (o==0x23) return "ST"; if (o==0x13) return "OPI";
        if (o==0x33) return "OP"; if (o==0x37) return "LUI"; if (o==0x17) return "AUIP";
        if (o==0x73) return "SYS"; return "?"; }
    public static void main(String[] a) throws Exception {
        File src = new File(a[0]);
        String hexPath = a[1];
        int maxTick = Integer.parseInt(a[2]);
        LogisimFile lf = LogisimFile.load(src, new Loader(null));
        String kw = a.length > 3 ? a[3] : "\u6c14\u6ce1";
        Circuit c = null;
        for (Circuit cc : lf.getCircuits()) if (cc.getName().contains(kw)) { c = cc; break; }
        if (c == null) { System.out.println("circuit not found: " + kw); return; }
        System.out.println("# circuit = " + c.getName());
        Map<String, Location> lab = new TreeMap<>();
        for (Component comp : c.getNonWires()) {
            if (!comp.getFactory().getName().equals("Tunnel")) continue;
            String l2 = null;
            for (Attribute<?> at : comp.getAttributeSet().getAttributes())
                if (at.getName().equals("label")) l2 = String.valueOf(comp.getAttributeSet().getValue(at));
            if (l2 != null && !l2.isEmpty()) lab.putIfAbsent(l2, comp.getLocation());
        }
        Location flushLoc = Location.create(1310, 1380); // ID/EX.FLUSH pin
        Location ifFlushLoc = Location.create(620, 1380);  // IF/ID.FLUSH pin
        loadHex(c, hexPath);
        Project proj = new Project(lf);
        CircuitState st = proj.getCircuitState(c);
        Propagator prop = st.getPropagator();
        prop.propagate();
        for (int t = 1; t <= maxTick; t++) {
            prop.tick(); prop.propagate();
            int ifpc = Math.max(0, iv(st, lab.get("IF.PC")));
            int idpc = Math.max(0, iv(st, lab.get("ID.PC")));
            int idir = Math.max(0, iv(st, lab.get("ID.IR")));
            int expc = Math.max(0, iv(st, lab.get("EX.PC")));
            int exir = Math.max(0, iv(st, lab.get("EX.IR")));
            int b = iv(st, lab.get("B"));
            int brxe = iv(st, lab.get("BRXE"));
            int flush = iv(st, flushLoc);
            int iflush = iv(st, ifFlushLoc);
            int brbeq = iv(st, lab.get("BR_BEQ"));
            int brbne = iv(st, lab.get("BR_BNE"));
            int brbge = iv(st, lab.get("BR_BGE"));
            int brany = iv(st, lab.get("BRANY"));
            System.out.printf("t=%-4d IF=0x%05X ID=0x%05X(ID.IR=0x%08X/%s) EX=0x%05X(EX.IR=0x%08X/%s) B=%d BRXE=%d flIDEX=%d flIFID=%d BR_BEQ=%d BR_BNE=%d BR_BGE=%d BRANY=%d%n",
                t, ifpc, idpc, idir, op(idir), expc, exir, op(exir), b, brxe, flush, iflush, brbeq, brbne, brbge, brany);
        }
        System.exit(0);
    }
}
