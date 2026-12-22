import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import java.io.File;
import java.util.*;

public class RegionDump {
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
        String key = args[1];
        String sub; if(key.startsWith("@")) sub=key.substring(1); else switch(key){
            case "bubble": sub="\u6c14\u6ce1"; break;
            case "rconf":  sub="\u91cd\u5b9a\u5411\u51b2\u7a81"; break;
            case "bconf":  sub="\u6c14\u6ce1\u51b2\u7a81"; break;
            default: sub="\u91cd\u5b9a\u5411"; break;
        }
        Circuit c=null; for (Circuit cc: lf.getCircuits()) if (cc.getName().contains(sub)) { c=cc; break; }
        int x0=Integer.parseInt(args[2]), y0=Integer.parseInt(args[3]), x1=Integer.parseInt(args[4]), y1=Integer.parseInt(args[5]);
        // 收集线段，先按端点并查集，再补 T 型接头（端点落在另一条线段内部）
        List<int[]> segs=new ArrayList<>();
        for (Object wo : c.getWires()){ Wire w=(Wire)wo;
            int[] s={w.getEnd0().getX(),w.getEnd0().getY(),w.getEnd1().getX(),w.getEnd1().getY()};
            segs.add(s);
            u(s[0]+","+s[1], s[2]+","+s[3]); }
        for (int[] s: segs){
            for (int[] p: new int[][]{{s[0],s[1]},{s[2],s[3]}}){
                for (int[] t: segs){
                    if (t==s) continue;
                    int ax=t[0],ay=t[1],bx=t[2],by=t[3], px=p[0],py=p[1];
                    boolean on;
                    if (ax==bx) on = (px==ax) && py>=Math.min(ay,by) && py<=Math.max(ay,by);
                    else if (ay==by) on = (py==ay) && px>=Math.min(ax,bx) && px<=Math.max(ax,bx);
                    else on=false;
                    if (on) u(px+","+py, ax+","+ay);
                }
            }
        }
        Map<String,List<String>> tun=new HashMap<>();
        for (Component comp: c.getNonWires()) if (comp.getFactory().getName().equals("Tunnel")) { String lb=label(comp); if(lb!=null) tun.computeIfAbsent(lb,x->new ArrayList<>()).add(comp.getLocation().getX()+","+comp.getLocation().getY()); }
        for (List<String> L: tun.values()) for(int i=1;i<L.size();i++) u(L.get(0),L.get(i));
        Map<String,List<String>> netLab=new HashMap<>();
        for (Map.Entry<String,List<String>> e: tun.entrySet()) for (String loc: e.getValue()) netLab.computeIfAbsent(f(loc), x->new ArrayList<>()).add(e.getKey());
        Map<String,List<String>> netComp=new HashMap<>();
        Map<String,List<String>> netCompXY=new HashMap<>();
        for (Component comp: c.getNonWires()){ String lb=label(comp); String nm=comp.getFactory().getName()+(lb!=null&&!lb.isEmpty()?"["+lb+"]":""); int i=0;
            for (EndData e: comp.getEnds()){ String net=f(e.getLocation().getX()+","+e.getLocation().getY()); netComp.computeIfAbsent(net,x->new ArrayList<>()).add(nm+"#"+i+(e.isOutput()?"o":"i"));
                if (!comp.getFactory().getName().equals("Tunnel"))
                    netCompXY.computeIfAbsent(net,x->new ArrayList<>()).add(nm+"@"+comp.getLocation().getX()+","+comp.getLocation().getY()+"#"+i+(e.isOutput()?"o":"i"));
                i++; } }
        List<Component> list=new ArrayList<>();
        for (Component comp: c.getNonWires()){ Location l=comp.getLocation(); if(l.getX()>=x0&&l.getX()<=x1&&l.getY()>=y0&&l.getY()<=y1) list.add(comp); }
        Collections.sort(list,new Comparator<Component>(){ public int compare(Component a, Component b){ int d=Integer.compare(a.getLocation().getY(),b.getLocation().getY()); return d!=0?d:Integer.compare(a.getLocation().getX(),b.getLocation().getX()); }});
        for (Component comp: list){
            String lb=label(comp);
            StringBuilder sb=new StringBuilder();
            for (Attribute<?> a : comp.getAttributeSet().getAttributes()){
                String an=a.getName(); Object v=comp.getAttributeSet().getValue(a);
                if(an.equals("select")||an.equals("width")||an.equals("value")||an.equals("facing")||an.equals("incoming")||an.equals("fanout")) sb.append(an+"="+v+" ");
            }
            System.out.println("== "+comp.getFactory().getName()+(lb!=null&&!lb.isEmpty()?"["+lb+"]":"")+"@"+comp.getLocation()+" "+sb);
            int i=0;
            for (EndData e: comp.getEnds()){
                String loc=e.getLocation().getX()+","+e.getLocation().getY(); String net=f(loc);
                System.out.println("   #"+i+" "+(e.isOutput()?"OUT":"in ")+" "+loc+" lab="+netLab.getOrDefault(net,new ArrayList<>())+" peersXY="+netCompXY.getOrDefault(net,new ArrayList<>()));
                i++;
            }
        }
    }
}
