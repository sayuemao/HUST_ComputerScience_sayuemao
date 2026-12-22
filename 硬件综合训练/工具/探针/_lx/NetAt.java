import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import java.io.File;
import java.util.*;

/** 求某坐标所在整张网络上的所有元件。用法: NetAt <circ> <x,y> [circuitNameKeyword] */
public class NetAt {
    static Map<String,String> attrs(Component c){ Map<String,String> m=new HashMap<>();
        for(Attribute<?> a: c.getAttributeSet().getAttributes()) m.put(a.getName(), String.valueOf(c.getAttributeSet().getValue(a)));
        return m; }
    static boolean onSeg(int ax,int ay,int bx,int by,int px,int py){
        if(ax==bx && px==ax) return Math.min(ay,by)<=py && py<=Math.max(ay,by);
        if(ay==by && py==ay) return Math.min(ax,bx)<=px && px<=Math.max(ax,bx);
        return false;
    }
    static class UF { int[] p; UF(int n){p=new int[n]; for(int i=0;i<n;i++)p[i]=i;} int f(int x){ while(p[x]!=x){p[x]=p[p[x]];x=p[x];} return x;} void u(int x,int y){p[f(x)]=f(y);} }
    public static void main(String[] a) throws Exception {
        LogisimFile lf = LogisimFile.load(new File(a[0]), new Loader(null));
        String[] xy = a[1].split(",");
        int tx=Integer.parseInt(xy[0].trim()), ty=Integer.parseInt(xy[1].trim());
        String kw = a.length>2 ? a[2] : "\u6c14\u6ce1";
        Circuit main=null;
        for (Circuit c: lf.getCircuits()) if (c.getName().contains(kw)) { main=c; break; }
        if(main==null){ System.out.println("circuit not found"); return; }
        System.out.println("circuit = "+main.getName());
        List<int[]> wires=new ArrayList<>();
        for (Component comp: main.getWires()){ Wire w=(Wire)comp;
            wires.add(new int[]{w.getEnd0().getX(),w.getEnd0().getY(),w.getEnd1().getX(),w.getEnd1().getY()}); }
        List<Component> comps=new ArrayList<>(main.getNonWires());
        // collect points: all wire endpoints + all pin locations
        Map<String,Integer> id=new HashMap<>(); List<int[]> pts=new ArrayList<>();
        for(int[] w: wires){
            for(int[] p: new int[][]{{w[0],w[1]},{w[2],w[3]}}){
                String k=p[0]+","+p[1]; if(!id.containsKey(k)){ id.put(k,pts.size()); pts.add(p);} }
        }
        for(Component c: comps) for(EndData e: c.getEnds()){
            Location L=e.getLocation(); String k=L.getX()+","+L.getY();
            if(!id.containsKey(k)){ id.put(k,pts.size()); pts.add(new int[]{L.getX(),L.getY()}); }
        }
        UF uf=new UF(pts.size());
        for(int[] w: wires) uf.u(id.get(w[0]+","+w[1]), id.get(w[2]+","+w[3]));
        // union pins onto wires (endpoint or on-segment)
        for(Component c: comps) for(EndData e: c.getEnds()){
            Location L=e.getLocation();
            for(int[] w: wires) if(onSeg(w[0],w[1],w[2],w[3],L.getX(),L.getY())) uf.u(id.get(L.getX()+","+L.getY()), id.get(w[0]+","+w[1]));
        }
        String tk=tx+","+ty;
        if(!id.containsKey(tk)){ System.out.println("no point/wire/pin @"+tk); return; }
        int root=uf.f(id.get(tk));
        System.out.println("net root #"+root+" @("+tx+","+ty+")");
        Set<String> netPts=new LinkedHashSet<>();
        for(int i=0;i<pts.size();i++) if(uf.f(i)==root) netPts.add(pts.get(i)[0]+","+pts.get(i)[1]);
        System.out.println("net points: "+netPts.size());
        if(a.length>3 && a[3].equals("-p")) System.out.println("  pts="+netPts);
        System.out.println("==== components on net ====");
        for(Component c: comps) for(EndData e: c.getEnds()){
            Location L=e.getLocation();
            if(netPts.contains(L.getX()+","+L.getY())){
                Map<String,String> at=attrs(c);
                String extra="";
                if(c.getFactory().getName().equals("Tunnel")) extra=" label="+at.get("label");
                if(c.getFactory().getName().equals("Pin")) extra=" label="+at.get("label");
                System.out.printf("  %-16s @(%d,%d) pin(%d,%d) %s%s%n",
                    c.getFactory().getName(), c.getLocation().getX(), c.getLocation().getY(),
                    L.getX(), L.getY(), e.isOutput()?"OUT":"IN", extra);
            }
        }
        System.exit(0);
    }
}
