import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import java.io.File;
import java.util.*;

public class PortTrace {
    static Map<String,String> par = new HashMap<>();
    static String f(String x){ par.putIfAbsent(x,x); while(!par.get(x).equals(x)){ par.put(x, par.get(par.get(x))); x=par.get(x);} return x; }
    static void u(String a, String b){ par.putIfAbsent(a,a); par.putIfAbsent(b,b); String ra=f(a),rb=f(b); if(!ra.equals(rb)) par.put(ra,rb); }
    static String label(Component comp){
        for (Attribute<?> a : comp.getAttributeSet().getAttributes())
            if (a.getName().equals("label")) return String.valueOf(comp.getAttributeSet().getValue(a));
        return null;
    }
    public static void main(String[] args) throws Exception {
        LogisimFile lf = LogisimFile.load(new File(args[0]), new Loader(null));
        String key = args.length>1?args[1]:"redir";
        String sub; if(key.startsWith("@")) sub=key.substring(1); else switch(key){
            case "bubble": sub="\u6c14\u6ce1"; break;
            case "rconf":  sub="\u91CD\u5b9a\u5411\u51b2\u7a81"; break;
            case "bconf":  sub="\u6c14\u6ce1\u51b2\u7a81"; break;
            default: sub="\u91CD\u5b9a\u5411"; break;
        }
        Circuit c=null; for (Circuit cc: lf.getCircuits()) if (cc.getName().contains(sub)) { c=cc; break; }
        for (Object wo : c.getWires()){ Wire w=(Wire)wo; u(w.getEnd0().getX()+","+w.getEnd0().getY(), w.getEnd1().getX()+","+w.getEnd1().getY()); }
        Map<String,List<String>> tun=new HashMap<>();
        for (Component comp: c.getNonWires()) if (comp.getFactory().getName().equals("Tunnel")) { String lb=label(comp); if(lb!=null) tun.computeIfAbsent(lb,x->new ArrayList<>()).add(comp.getLocation().getX()+","+comp.getLocation().getY()); }
        for (List<String> L: tun.values()) for(int i=1;i<L.size();i++) u(L.get(0),L.get(i));
        Map<String,List<String>> netLab=new HashMap<>();
        for (Map.Entry<String,List<String>> e: tun.entrySet()) for (String loc: e.getValue()) netLab.computeIfAbsent(f(loc), x->new ArrayList<>()).add(e.getKey());
        Map<String,List<String>> netComp=new HashMap<>();
        for (Component comp: c.getNonWires()){ String lb=label(comp); String nm=comp.getFactory().getName()+(lb!=null&&!lb.isEmpty()?"["+lb+"]":""); int i=0;
            for (EndData e: comp.getEnds()){ String net=f(e.getLocation().getX()+","+e.getLocation().getY()); netComp.computeIfAbsent(net,x->new ArrayList<>()).add(nm+"#"+i+(e.isOutput()?"o":"i")); i++; } }

        // find component at loc
        int mx=Integer.parseInt(args[2]), my=Integer.parseInt(args[3]);
        Component target=null;
        for (Component comp: c.getNonWires()) if (comp.getLocation().equals(Location.create(mx,my))) { target=comp; break; }
        if (target==null){ System.out.println("no component at "+mx+","+my); return; }
        System.out.println("component "+target.getFactory().getName()+"@"+mx+","+my+" ends="+target.getEnds().size());
        int idx=0;
        for (EndData e: target.getEnds()){
            String loc=e.getLocation().getX()+","+e.getLocation().getY();
            String net=f(loc);
            System.out.println("  #"+idx+" "+(e.isOutput()?"OUT":"in")+" loc="+loc+" net="+net);
            System.out.println("      peers: "+netComp.getOrDefault(net,new ArrayList<>()));
            System.out.println("      labels: "+netLab.getOrDefault(net,new ArrayList<>()));
            idx++;
        }
    }
}
