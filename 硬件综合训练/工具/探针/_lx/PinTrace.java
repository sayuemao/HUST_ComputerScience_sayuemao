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

/** print top-level Pin values per tick. usage: PinTrace <circ> <hex> <maxTick> <keyword> [-f out] [-phaseA] */
public class PinTrace {
    static String vs(CircuitState s, Location loc){ Value v=s.getValue(loc);
        if(v==null) return "null"; if(v.isErrorValue()) return "ERR"; if(v.isUnknown()) return "U";
        if(v.getWidth()==1) return String.valueOf(v.toIntValue());
        return String.format("0x%X", v.toIntValue()&0xFFFFFFFFL); }
    static void loadHex(Circuit c, String p) throws Exception {
        Component rom=null;
        for(Component comp: c.getNonWires()) if(comp.getFactory().getClass().getName().endsWith(".Rom")){rom=comp;break;}
        if(rom==null){System.out.println("# ROM not found");return;}
        Object mc=rom.getAttributeSet().getValue(Rom.CONTENTS_ATTR);
        try{ Method clr=mc.getClass().getMethod("clear"); clr.setAccessible(true); clr.invoke(mc);}catch(NoSuchMethodException e){}
        Method setM=mc.getClass().getMethod("set",long.class,int.class); setM.setAccessible(true);
        int a=0;
        for(String line: Files.readAllLines(Paths.get(p))){ line=line.trim();
            if(line.isEmpty()||line.startsWith("v2.0")) continue;
            for(String tok: line.split("\\s+")){ if(tok.isEmpty()) continue;
                setM.invoke(mc,(long)a,(int)Long.parseLong(tok.replace("0x",""),16)); a++; } }
    }
    public static void main(String[] x) throws Exception {
        LogisimFile lf=LogisimFile.load(new File(x[0]),new Loader(null));
        String hex=x[1]; int maxT=Integer.parseInt(x[2]);
        String kw = x.length>3? x[3] : "RISC-V";
        String outf=null; boolean phaseA=false;
        for(int i=4;i<x.length;i++){ if(x[i].equals("-f")&&i+1<x.length) outf=x[++i];
            else if(x[i].equals("-phaseA")) phaseA=true; }
        Circuit c=null; for(Circuit cc: lf.getCircuits()) if(cc.getName().contains(kw)){c=cc;break;}
        if(c==null){System.out.println("circuit not found");return;}
        List<Component> pins=new ArrayList<>();
        Map<String,Location> tun=new LinkedHashMap<>();
        for(Component comp: c.getNonWires()){
            String fn=comp.getFactory().getName();
            String l=null; for(Attribute<?> at: comp.getAttributeSet().getAttributes()) if(at.getName().equals("label")) l=String.valueOf(comp.getAttributeSet().getValue(at));
            if(fn.equals("Pin")) pins.add(comp);
            else if(fn.equals("Tunnel")&&l!=null&&!l.isEmpty()&&(l.equals("总周期数")||l.equals("halt")||l.equals("CLK")||l.equals("INT")||l.equals("IE")||l.equals("URET")
                    ||l.equals("IRA")||l.equals("IRB")||l.equals("IRC")||l.equals("W1")||l.equals("W2")||l.equals("W3")
                    ||l.equals("IR1")||l.equals("IR2")||l.equals("IR3")||l.contains("中断")
                    ||l.equals("RET_PC")||l.equals("CSRRW_UEPC")||l.equals("CSRSI_UEPC")||l.equals("CSR_MIE_RD"))) tun.putIfAbsent(l, comp.getLocation());
        }
        pins.sort((a,b)-> a.getLocation().getY()!=b.getLocation().getY()? a.getLocation().getY()-b.getLocation().getY() : a.getLocation().getX()-b.getLocation().getX());
        List<String> names=new ArrayList<>();
        List<Location> locs=new ArrayList<>();
        for(Component p: pins){ String l=null; for(Attribute<?> at: p.getAttributeSet().getAttributes()) if(at.getName().equals("label")) l=String.valueOf(p.getAttributeSet().getValue(at));
            names.add(l==null?"?":l); locs.add(p.getLocation()); }
        Project proj=new Project(lf); CircuitState st=proj.getCircuitState(c);
        Propagator prop=st.getPropagator(); prop.propagate();
        if(!hex.equals("-")) loadHex(c,hex);
        prop.propagate();
        StringBuilder sb=new StringBuilder();
        sb.append("circuit=").append(c.getName()).append("  hex=").append(hex).append("\n");
        sb.append("tick ").append(String.join(" ", names));
        for(String k: tun.keySet()) sb.append(" ").append(k);
        sb.append("\n");
        for(int t=1;t<=maxT;t++){
            prop.tick();
            if(phaseA){ sb.append(t); for(Location L: locs) sb.append(' ').append(vs(st,L));
                for(Map.Entry<String,Location> e: tun.entrySet()) sb.append(' ').append(vs(st,e.getValue())); sb.append('\n'); prop.propagate(); }
            else { prop.propagate(); sb.append(t);
                for(Location L: locs) sb.append(' ').append(vs(st,L));
                for(Map.Entry<String,Location> e: tun.entrySet()) sb.append(' ').append(vs(st,e.getValue()));
                sb.append('\n'); }
        }
        if(outf!=null){ java.io.PrintWriter pw=new java.io.PrintWriter(outf,"UTF-8"); pw.print(sb); pw.close(); System.out.println("written "+outf+" rows="+maxT); }
        else System.out.print(sb);
        System.exit(0);
    }
}
