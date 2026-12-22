import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import java.io.File;

/** 打印某坐标元件的所有引脚坐标(不跑仿真)。用法: PinsAt <circ> <x> <y> [circuitKeyword] */
public class PinsAt {
    public static void main(String[] a) throws Exception {
        LogisimFile lf = LogisimFile.load(new File(a[0]), new Loader(null));
        int x=Integer.parseInt(a[1]), y=Integer.parseInt(a[2]);
        String kw = a.length>3 ? a[3] : "\u6c14\u6ce1";
        Circuit c=null; for(Circuit cc: lf.getCircuits()) if(cc.getName().contains(kw)){c=cc;break;}
        if(c==null){System.out.println("nf");return;}
        System.out.println("circuit="+c.getName());
        Component t=null;
        for(Component comp: c.getNonWires()) if(comp.getLocation().equals(Location.create(x,y))){t=comp;break;}
        if(t==null){System.out.println("no comp @"+x+","+y);return;}
        System.out.println("comp="+t.getFactory().getName()+" @"+t.getLocation());
        for(Attribute<?> at: t.getAttributeSet().getAttributes())
            System.out.println("   attr "+at.getName()+"="+t.getAttributeSet().getValue(at));
        for(EndData e: t.getEnds())
            System.out.printf("   %-4s pin(%d,%d) w=%d%n", e.isOutput()?"OUT":"IN",
                e.getLocation().getX(), e.getLocation().getY(), e.getWidth().getWidth());
        System.exit(0);
    }
}
