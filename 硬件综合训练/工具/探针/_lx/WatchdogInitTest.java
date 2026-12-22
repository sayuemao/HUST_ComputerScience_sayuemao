import com.cburch.logisim.file.*;
import com.cburch.logisim.circuit.*;
import com.cburch.logisim.proj.*;
import java.io.File;

public class WatchdogInitTest {
    public static void main(String[] args) throws Exception {
        final Thread main = Thread.currentThread();
        new Thread(() -> {
            try { Thread.sleep(20000); } catch (InterruptedException e) {}
            System.out.println("=== WATCHDOG: main thread stuck, dumping stacks ===");
            for (java.lang.management.ThreadInfo ti : java.lang.management.ManagementFactory.getThreadMXBean().dumpAllThreads(true, true)) {
                if (ti.getThreadId() == main.getId() || ti.getThreadName().contains("main")) {
                    System.out.println("--- " + ti.getThreadName() + " ---");
                    for (StackTraceElement st : ti.getStackTrace()) System.out.println("    " + st);
                }
            }
            System.out.flush();
            System.exit(7);
        }).start();

        File src = new File(args[0]);
        System.out.println("[1] before load"); System.out.flush();
        Loader loader = new Loader(null);
        LogisimFile lf = LogisimFile.load(src, loader);
        System.out.println("[2] loaded"); System.out.flush();
        Circuit c = null;
        String key = args.length > 1 ? args[1] : "bubble";
        String sub;
        switch (key) {
            case "single": sub = "\u5355\u5468\u671f"; break;
            case "ideal":  sub = "\u7406\u60f3";     break;
            case "redir":  sub = "\u91CD\u5b9a\u5411"; break;
            case "conf":   sub = "\u51b2\u7a81\u68c0\u6d4b"; break;
            default:       sub = "\u6c14\u6ce1";     break;
        }
        System.out.println("[key] " + key + " -> substring len=" + sub.length()); System.out.flush();
        for (Circuit cc : lf.getCircuits()) if (cc.getName().contains(sub)) { c = cc; break; }
        if (c == null) { System.out.println("NOT FOUND"); System.exit(2); }
        System.out.println("[3] circuit=" + c.getName() + " nonWires=" + c.getNonWires().size()); System.out.flush();
        Project proj = new Project(lf);
        System.out.println("[4] project created"); System.out.flush();
        CircuitState st = proj.getCircuitState(c);
        System.out.println("[5] state created"); System.out.flush();
        Propagator prop = st.getPropagator();
        System.out.println("[6] starting propagate..."); System.out.flush();
        long t0 = System.currentTimeMillis();
        prop.propagate();
        System.out.println("propagate OK in " + (System.currentTimeMillis()-t0) + "ms");
        System.exit(0);
    }
}
