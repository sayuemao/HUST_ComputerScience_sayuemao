# -*- coding: utf-8 -*-
"""网络追踪：从某坐标出发，沿导线洪泛出整条网络，列出所有端点坐标 + 网络上的隧道标签。
用法:
  netprobe.py <circ> <电路名> find <隧道标签> [更多标签...]     # 先列出这些隧道在哪
  netprobe.py <circ> <电路名> <x,y> [更多 x,y ...]             # 洪泛这些点所在网络
"""
import re, sys, os

def load(p):
    return open(p, 'rb').read().decode('utf-8', 'replace')

def body_of(x, name):
    import re as _re
    m = _re.search(r'<circuit name="[^"]*%s">' % _re.escape(name), x)
    if not m:
        raise SystemExit('no host %s' % name)
    i = m.start()
    j = x.index('</circuit>', i)
    return x[i:j]

def parse(body):
    wires = []
    for m in re.finditer(r'<wire from="\((-?\d+),(-?\d+)\)" to="\((-?\d+),(-?\d+)\)"', body):
        a = (int(m.group(1)), int(m.group(2)))
        b = (int(m.group(3)), int(m.group(4)))
        wires.append((a, b))
    tunnels = []
    comps = []
    for m in re.finditer(r'<comp\b([^>]*?)>', body):
        a = dict(re.findall(r'([a-zA-Z_]+)="([^"]*)"', m.group(1)))
        nm = a.get('name', '')
        lm = re.match(r'\(?(-?\d+),(-?\d+)\)?$', a.get('loc', '').strip())
        if not lm:
            continue
        loc = (int(lm.group(1)), int(lm.group(2)))
        j = body.find('</comp>', m.end())
        inner = body[m.end():j] if j >= 0 else ''
        sub = dict(re.findall(r'<a\s+name="([^"]*)"\s+val="([^"]*)"\s*/>', inner))
        comps.append((nm, loc, sub))
    for nm, loc, sub in comps:
        if nm == 'Tunnel':
            tunnels.append((loc, sub.get('label')))
    pins = [(loc, sub.get('label')) for nm, loc, sub in comps if nm == 'Pin']
    return wires, tunnels, pins, comps

def on_seg(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b
    if ax == bx == px:
        return min(ay, by) <= py <= max(ay, by)
    if ay == by == py:
        return min(ax, bx) <= px <= max(ax, bx)
    return False

def flood(wires, start):
    """返回与该点相连的所有导线索引集合与坐标集合"""
    pts = {start}
    used = set()
    changed = True
    while changed:
        changed = False
        for i, (a, b) in enumerate(wires):
            if i in used:
                continue
            if a in pts or b in pts or any(on_seg(p, a, b) for p in list(pts)):
                used.add(i)
                pts.add(a); pts.add(b)
                changed = True
    return used, pts

if __name__ == '__main__':
    BASE = r"C:\Users\rui\Desktop\暂时使用\硬件综合训练"
    circ = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, r'3_调试_可删\_t222_ourctl.circ')
    cname = sys.argv[2] if len(sys.argv) > 2 else '◇气泡流水线'
    mode = sys.argv[3] if len(sys.argv) > 3 else 'find'
    body = body_of(load(circ), cname)
    wires, tunnels, pins, comps = parse(body)
    print('电路 %s: 导线 %d 条, 隧道 %d 个, Pin %d 个' % (cname, len(wires), len(tunnels), len(pins)))
    if mode == 'find':
        want = set(sys.argv[4:])
        for loc, lab in sorted(tunnels, key=lambda t: (t[0][1], t[0][0])):
            if lab in want:
                print('   隧道 %-14s @%s' % (lab, loc))
        for loc, lab in sorted(pins, key=lambda t: (t[0][1], t[0][0])):
            if lab in want:
                print('   Pin  %-14s @%s' % (lab, loc))
        sys.exit(0)
    for arg in sys.argv[3:]:
        m = re.match(r'\(?(-?\d+),(-?\d+)\)?$', arg.strip())
        if not m:
            continue
        start = (int(m.group(1)), int(m.group(2)))
        used, pts = flood(wires, start)
        # 隧道按 label 连通（Logisim 规则：同名 Tunnel 等同相连）
        for _ in range(20):
            labs = {l for c, l in tunnels if c in pts and l}
            added = False
            for c, l in tunnels:
                if l in labs and c not in pts:
                    pts.add(c); added = True
            if not added:
                break
            used, pts = flood(wires, start)
        tl = [t for t in tunnels if t[0] in pts]
        pl = [p for p in pins if p[0] in pts]
        oncomp = [(nm, c, s.get('label', '')) for nm, c, s in comps
                  if nm not in ('Tunnel', 'Pin', 'Text') and c in pts]
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        print('=' * 70)
        print('起点 %s -> 网络：%d 段导线, %d 个坐标点, 包围盒 x[%d..%d] y[%d..%d]'
              % (start, len(used), len(pts), min(xs), max(xs), min(ys), max(ys)))
        print('   隧道:', ['%s@%s' % (l, c) for c, l in tl])
        print('   Pin :', ['%s@%s' % (l, c) for c, l in pl])
        print('   元件:', ['%s@%s%s' % (n, c, ('(' + lb + ')') if lb else '') for n, c, lb in oncomp])
