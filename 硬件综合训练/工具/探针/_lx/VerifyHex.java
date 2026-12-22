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

/** 装 hex -> 跑到 halt -> 打印关键隧道(总周期/LedData/分支数/气泡)。用法: VerifyHex <circ> <hex> <maxTick> [keyword] */
public class VerifyHex {
    static String vs(CircuitState s, Location loc){ Value v=s.getValue(loc);
        if(v==null) return "null"; if(v.isErrorValue()) return "ERR"; if(v.isUnknown()) return "UNKNOWN";
        if(v.getWidth()==1) return String.valueOf(v.toIntValue());
        return String.format("0x%X", v.toIntValue()&0xFFFFFFFFL); }
    static int iv(CircuitState s, Location loc){ Value v=s.getValue(loc);
        if(v==null||v.isErrorValue()||v.isUnknown()) return -1; return v.toIntValue(); }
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
        String kw = x.length>3? x[3] : "\u6c14\u6ce1";
        Circuit c=null; for(Circuit cc: lf.getCircuits()) if(cc.getName().contains(kw)){c=cc;break;}
        if(c==null){System.out.println("circuit not found");return;}
        Map<String,Location> lab=new TreeMap<>();
        for(Component comp: c.getNonWires()){ if(!comp.getFactory().getName().equals("Tunnel")) continue;
            String l=null; for(Attribute<?> at: comp.getAttributeSet().getAttributes()) if(at.getName().equals("label")) l=String.valueOf(comp.getAttributeSet().getValue(at));
            if(l!=null&&!l.isEmpty()) lab.putIfAbsent(l, comp.getLocation()); }
        Project proj=new Project(lf); CircuitState st=proj.getCircuitState(c);
        Propagator prop=st.getPropagator(); prop.propagate();
        loadHex(c,hex); prop.propagate();
        Location h=lab.get("halt"); int ht=-1;
        for(int t=1;t<=maxT;t++){ prop.tick(); prop.propagate(); if(h!=null&&iv(st,h)==1){ht=t;break;} }
        StringBuilder sb=new StringBuilder("halted@"+ht+"  ");
        for(String k: new String[]{"总周期数","LedData","条件分支成功数","无条件分支数","插入气泡数"})
            if(lab.containsKey(k)) sb.append(k+"="+vs(st,lab.get(k))+"  ");
        System.out.println(sb.toString());
        System.exit(0);
    }
}
