import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.*;
import com.cburch.logisim.data.*;
import java.io.File;
import java.util.*;

public class CycleDetectAll {
    static LogisimFile lf;
    static Map<String, Boolean> seqCache = new HashMap<>();

    static boolean isSeqPrimitive(String name) {
        String n = name.toLowerCase();
        return n.contains("register") || n.contains("flip-flop") || n.contains("flipflop")
            || n.contains("ram") || n.contains("rom") || n.contains("counter")
            || n.contains("clock") || n.contains("random") || n.contains("sequence");
    }
    static boolean isWiring(String name) {
        String n = name.toLowerCase();
        return n.equals("tunnel") || n.equals("pin") || n.equals("probe")
            || n.equals("constant") || n.equals("wire")
            || n.contains("pull") || n.equals("power") || n.equals("ground");
    }
    static boolean isSubcircuit(Component comp) {
        return comp.getFactory() instanceof SubcircuitFactory;
    }
    static String subName(Component comp) {
        if (comp.getFactory() instanceof SubcircuitFactory)
            return ((SubcircuitFactory) comp.getFactory()).getSubcircuit().getName();
        return null;
    }
    static boolean isSequentialCircuit(String cname) {
        if (seqCache.containsKey(cname)) return seqCache.get(cname);
        boolean res = false;
        for (Circuit cc : lf.getCircuits()) if (cc.getName().equals(cname)) { res = circuitHasSeq(cc); break; }
        seqCache.put(cname, res);
        return res;
    }
    static boolean circuitHasSeq(Circuit cc) {
        for (Component comp : cc.getNonWires()) {
            String fn = comp.getFactory().getName();
            if (isSeqPrimitive(fn)) return true;
            if (isSubcircuit(comp)) {
                String sub = subName(comp);
                if (sub != null && isSequentialCircuit(sub)) return true;
            }
        }
        return false;
    }

    public static void main(String[] args) throws Exception {
        lf = LogisimFile.load(new File(args[0]), new Loader(null));
        for (Circuit c : lf.getCircuits()) {
            List<String> cycles = detect(c);
            if (!cycles.isEmpty()) {
                System.out.println("### circuit [" + c.getName() + "] : " + cycles.size() + " cycle(s)");
                for (String s : cycles) System.out.println("   " + s);
            }
        }
        System.out.println("SCAN DONE");
    }

    static List<String> detect(Circuit c) {
        Map<String,String> par = new HashMap<>();
        java.util.function.BiConsumer<String,String> uu = (a,b) -> {};
        // local union-find via arrays workaround: use inner class
        Uf uf = new Uf();
        for (Object wo : c.getWires()) {
            Wire w = (Wire) wo;
            uf.u(w.getEnd0().getX()+","+w.getEnd0().getY(), w.getEnd1().getX()+","+w.getEnd1().getY());
        }
        Map<String,List<String>> tun = new HashMap<>();
        for (Component comp : c.getNonWires()) {
            if (comp.getFactory().getName().equals("Tunnel")) {
                String lab = null;
                for (Attribute<?> a : comp.getAttributeSet().getAttributes())
                    if (a.getName().equals("label")) lab = String.valueOf(comp.getAttributeSet().getValue(a));
                if (lab != null) tun.computeIfAbsent(lab, x->new ArrayList<>()).add(comp.getLocation().getX()+","+comp.getLocation().getY());
            }
        }
        for (List<String> L : tun.values()) for (int i=1;i<L.size();i++) uf.u(L.get(0), L.get(i));

        Map<String, List<String>> adj = new HashMap<>();
        Map<String, String> edgeComp = new HashMap<>();
        List<String> selfLoops = new ArrayList<>();
        for (Component comp : c.getNonWires()) {
            String fn = comp.getFactory().getName();
            if (isWiring(fn) || isSeqPrimitive(fn)) continue;
            if (isSubcircuit(comp)) {
                String sub = subName(comp);
                if (sub == null) continue;
                // OVER-APPROX: treat ALL sub-circuits as combinational (add in->out edges)
            }
            List<String> ins = new ArrayList<>(), outs = new ArrayList<>();
            for (EndData e : comp.getEnds()) {
                String net = uf.f(e.getLocation().getX()+","+e.getLocation().getY());
                if (e.isOutput()) outs.add(net); else ins.add(net);
            }
            String desc = fn + "@(" + comp.getLocation().getX() + "," + comp.getLocation().getY() + ")";
            for (String o : outs) for (String i : ins) {
                if (i.equals(o)) { selfLoops.add("SELF-LOOP " + desc + " net=" + o); continue; }
                adj.computeIfAbsent(i, x->new ArrayList<>()).add(o);
                edgeComp.putIfAbsent(i+">"+o, desc);
            }
        }
        List<String> out = new ArrayList<>(selfLoops);
        Map<String,Integer> color = new HashMap<>();
        for (String start : adj.keySet()) {
            if (color.getOrDefault(start,0)!=0) continue;
            List<String> stack = new ArrayList<>();
            String cyc = dfs(start, adj, color, stack, edgeComp);
            if (cyc != null) { out.add(cyc); if (out.size() > 5) break; }
        }
        return out;
    }

    static class Uf {
        Map<String,String> par = new HashMap<>();
        String f(String x){ par.putIfAbsent(x,x); while(!par.get(x).equals(x)){ par.put(x, par.get(par.get(x))); x=par.get(x);} return x; }
        void u(String a, String b){ par.putIfAbsent(a,a); par.putIfAbsent(b,b); String ra=f(a),rb=f(b); if(!ra.equals(rb)) par.put(ra,rb); }
    }

    static String dfs(String u, Map<String,List<String>> adj, Map<String,Integer> color,
                      List<String> stack, Map<String,String> edgeComp) {
        color.put(u, 1); stack.add(u);
        for (String v : adj.getOrDefault(u, new ArrayList<>())) {
            int cv = color.getOrDefault(v,0);
            if (cv == 0) { String r = dfs(v, adj, color, stack, edgeComp); if (r != null) return r; }
            else if (cv == 1) {
                int idx = stack.indexOf(v);
                if (idx < 0) continue;
                List<String> path = stack.subList(idx, stack.size());
                StringBuilder sb = new StringBuilder("CYCLE: ");
                for (int i=0;i<path.size();i++) {
                    sb.append(path.get(i));
                    if (i < path.size()-1) sb.append(" --["+edgeComp.getOrDefault(path.get(i)+">"+path.get(i+1),"?")+"]--> ");
                }
                sb.append(" --["+edgeComp.getOrDefault(path.get(path.size()-1)+">"+v,"?")+"]--> "+v);
                return sb.toString();
            }
        }
        color.put(u, 2); stack.remove(stack.size()-1);
        return null;
    }
}
