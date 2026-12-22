import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import com.cburch.logisim.proj.*;
import java.io.File;
import java.util.*;
public class CompPins {
    static String vs(CircuitState s, Location loc){
        Value v=s.getValue(loc);
        if(v==null) return "null"; if(v.isErrorValue()) return "E"; if(v.isUnknown()) return "U";
        if(v.getWidth()==1) return String.valueOf(v.toIntValue());
        return String.format("0x%X",v.toIntValue()&0xFFFFFFFFL);
    }
    public static void main(String[] args) throws Exception {
        LogisimFile lf=LogisimFile.load(new File(args[0]),new Loader(null));
        String sub="\u6c14\u6ce1"; int lx=Integer.parseInt(args[2]), ly=Integer.parseInt(args[3]), maxT=Integer.parseInt(args[4]);
        Circuit c=null;
        for(Circuit cc: lf.getCircuits()) if(cc.getName().contains(sub)){c=cc;break;}
        if(c==null){System.out.println("nf");return;}
        Component target=null;
        for(Component comp:c.getNonWires()){
            if(comp.getLocation().equals(Location.create(lx,ly))){target=comp;break;}
        }
        if(target==null){System.out.println("no comp at "+lx+","+ly);return;}
        Project proj=new Project(lf); CircuitState st=proj.getCircuitState(c);
        Propagator prop=st.getPropagator(); prop.propagate();
        for(int t=1;t<=maxT;t++){
            prop.tick(); prop.propagate();
            int halt=0; for(Component comp:c.getNonWires()){if(comp.getFactory().getName().equals("Tunnel")){
                String lab=""; for(Attribute<?> a:comp.getAttributeSet().getAttributes()) if(a.getName().equals("label")) lab=String.valueOf(comp.getAttributeSet().getValue(a));
                if("halt".equals(lab)){halt=vs(st,comp.getLocation()).equals("1")?1:0;}
            } if(halt==1) break;}
            if(halt==1){System.out.println("halted t="+t);break;}
        }
        // after run, dump all ports
        System.out.println("component "+target.getFactory().getName()+" @"+target.getLocation());
        for(EndData e: target.getEnds()){
            String io=e.isOutput()?"OUT":"in ";
            String lab="";
            System.out.println("  "+io+" end@("+e.getLocation().getX()+","+e.getLocation().getY()+") w="+e.getWidth()+" val="+vs(st,e.getLocation()));
        }
        System.exit(0);
    }
}
