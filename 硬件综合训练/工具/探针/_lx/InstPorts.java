import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import com.cburch.logisim.instance.*;
import java.io.File;
import java.lang.reflect.*;

public class InstPorts {
    public static void main(String[] args) throws Exception {
        LogisimFile lf = LogisimFile.load(new File(args[0]), new Loader(null));
        String kw = args[1];
        Method gp = CircuitAttributes.class.getDeclaredMethod("getPinInstances");
        gp.setAccessible(true);
        for (Circuit c : lf.getCircuits()) {
            for (Component comp : c.getNonWires()) {
                if (!(comp.getFactory() instanceof SubcircuitFactory)) continue;
                if (!comp.getFactory().getDisplayName().contains(kw)) continue;
                System.out.println("### " + comp.getFactory().getDisplayName() + " in <" + c.getName() + "> @ " + comp.getLocation());
                Instance[] pins = (Instance[]) gp.invoke(comp.getAttributeSet());
                java.util.List<EndData> ends = comp.getEnds();
                for (int i = 0; i < ends.size(); i++) {
                    String lab = "?";
                    if (pins != null && i < pins.length && pins[i] != null) {
                        Object v = pins[i].getAttributeValue(StdAttr.LABEL);
                        lab = (v == null) ? "" : String.valueOf(v);
                    }
                    System.out.printf("   %2d %-12s %-4s %s%n", i, ends.get(i).getLocation(),
                            ends.get(i).isOutput() ? "OUT" : "IN", lab);
                }
            }
        }
        System.exit(0);
    }
}
