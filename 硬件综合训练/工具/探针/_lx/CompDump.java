import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import com.cburch.logisim.instance.*;
import java.io.File;
import java.util.*;

public class CompDump {
    public static void main(String[] args) throws Exception {
        File src = new File(args[0]);
        int x0=Integer.parseInt(args[1]), y0=Integer.parseInt(args[2]), x1=Integer.parseInt(args[3]), y1=Integer.parseInt(args[4]);
        Loader loader = new Loader(null);
        LogisimFile lf = LogisimFile.load(src, loader);
        Circuit c=null;
        for (Circuit cc: lf.getCircuits()) if (cc.getName().contains("RISC-V")){c=cc;break;}
        System.out.println("=== components in bbox ["+x0+","+y0+"]-["+x1+","+y1+"] ===");
        for (Component comp : c.getNonWires()){
            Location loc=comp.getLocation();
            int x=loc.getX(), y=loc.getY();
            if (x<x0||x>x1||y<y0||y>y1) continue;
            String fn=comp.getFactory().getName();
            String lab=null;
            if (fn.equals("Tunnel")) for (Attribute<?> a: comp.getAttributeSet().getAttributes()) if(a.getName().equals("label")) lab=String.valueOf(comp.getAttributeSet().getValue(a));
            System.out.println(fn+" @"+loc+(lab!=null?(" label="+lab):""));
            for (EndData e: comp.getEnds()){
                System.out.println("     end#"+comp.getEnds().indexOf(e)+" @"+e.getLocation()+" "+(e.isOutput()?"OUT":"in")+" w="+(e.getWidth()!=null?e.getWidth().getWidth():"?"));
            }
        }
        System.out.println("=== wires in bbox ===");
        for (Object wo: c.getWires()){
            Wire w=(Wire)wo;
            int fx=w.getEnd0().getX(), fy=w.getEnd0().getY(), tx=w.getEnd1().getX(), ty=w.getEnd1().getY();
            if ((fx>=x0&&fx<=x1&&fy>=y0&&fy<=y1)||(tx>=x0&&tx<=x1&&ty>=y0&&ty<=y1))
                System.out.println("  ("+fx+","+fy+") -> ("+tx+","+ty+")");
        }
    }
}
