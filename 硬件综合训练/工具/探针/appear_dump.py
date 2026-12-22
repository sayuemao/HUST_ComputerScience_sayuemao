# -*- coding: utf-8 -*-
"""导出某电路的 <appear>（实例引脚落点）+ 内部 Pin 标签，用于跨文件比对。
用法: appear_dump.py [<circ> <电路名>]
"""
import re, sys, os

def load(p):
    return open(p, 'rb').read().decode('utf-8', 'replace')

def body_of(x, name):
    key = '<circuit name="%s">' % name
    i = x.index(key)
    j = x.index('</circuit>', i)
    return x[i:j]

def attrs(s):
    return dict(re.findall(r'([a-zA-Z_]+)="([^"]*)"', s))

TAG = re.compile(r'<(comp|circ-port)\b([^>]*?)(/?)>', re.S)

def comps(body):
    """返回 [(tagname, attrs, inner)]，inner 到下一个 <comp 或 </circuit> 为止"""
    out = []
    for m in TAG.finditer(body):
        tag = m.group(1)
        a = attrs(m.group(2))
        if m.group(3) == '/':
            inner = ''
        else:
            j = body.find('</%s>' % tag, m.end())
            inner = body[m.end():j] if j >= 0 else ''
        out.append((tag, a, inner))
    return out

def subattrs(inner):
    """把 <a name="X" val="Y"/> 解析成 {X: Y}"""
    d = {}
    for m in re.finditer(r'<a\s+name="([^"]*)"\s+val="([^"]*)"\s*/>', inner):
        d[m.group(1)] = m.group(2)
    return d

def parse_pins(body):
    out = []
    for tag, a, inner in comps(body):
        if tag != 'comp' or a.get('name') != 'Pin':
            continue
        ia = subattrs(inner)
        m = re.match(r'\(?(-?\d+),(-?\d+)\)?$', a.get('loc', '').strip())
        if not m:
            continue
        out.append(((int(m.group(1)), int(m.group(2))), ia.get('label'),
                    ia.get('width', '1'), ia.get('output') == 'true'))
    return out

def parse_appear(body):
    m = re.search(r'<appear>(.*?)</appear>', body, flags=re.S)
    if not m:
        return None, []
    blk = m.group(1)
    ports = []
    for tag, a, inner in comps(blk):
        if tag != 'circ-port':
            continue
        m2 = re.match(r'\(?(-?\d+),(-?\d+)\)?$', a.get('pin', '').strip())
        ports.append(dict(pin=(int(m2.group(1)), int(m2.group(2))) if m2 else None,
                          x=int(a.get('x', -9999)), y=int(a.get('y', -9999)),
                          w=int(a.get('width', 1)), h=int(a.get('height', 1))))
    shapes = re.sub(r'<circ-port\b[^>]*?/>', '', blk).strip()
    return shapes, ports

def report(path, cname, label):
    x = load(path)
    body = body_of(x, cname)
    shapes, ports = parse_appear(body)
    P = parse_pins(body)
    lab = {p: (l or '(无名)') for p, l, w, o in P}
    wid = {p: w for p, l, w, o in P}
    print('=' * 80)
    print('%s  ::  %s   [%s]' % (label, cname, os.path.basename(path)))
    print('   内部 Pin 数 = %d | appear 端口数 = %d' % (len(P), len(ports)))
    if shapes:
        print('   appear 图形:', shapes[:200])
    print('   --- appear 端口（按 y,x 排序）---')
    for pt in sorted(ports, key=lambda t: (t['y'], t['x'])):
        p = pt['pin']
        has = p in lab
        print('     画在(%4d,%4d) %2dx%-2d  <- 引脚(%4s,%4s) w=%-3s %s' % (
            pt['x'], pt['y'], pt['w'], pt['h'],
            p[0] if p else '?', p[1] if p else '?',
            wid.get(p, '-') if has else '-',
            lab.get(p, '【该坐标无 Pin!】')))
    return lab, ports, shapes

if __name__ == '__main__':
    BASE = r"C:\Users\rui\Desktop\暂时使用\硬件综合训练"
    if len(sys.argv) >= 3:
        report(sys.argv[1], sys.argv[2], 'ARGS')
    else:
        A = os.path.join(BASE, r'0_交付\cpu21-riscv_气泡流水线.circ')
        B = os.path.join(BASE, r'4_资料\别人电路参考\222cpu21-riscv.circ')
        la, pa, sa = report(A, '◆单周期硬布线控制器', '【我方】')
        print()
        lb, pb, sb = report(B, '◆单周期硬布线控制器', '【222参考】')
        print()
        print('#' * 80)
        print('逐落点比对（key = appear 的 x,y）')
        da = {(p['x'], p['y']): p for p in pa}
        db = {(p['x'], p['y']): p for p in pb}
        for k in sorted(set(da) | set(db), key=lambda t: (t[1], t[0])):
            a, b = da.get(k), db.get(k)
            fa = ('%-12s' % (la.get(a['pin']) or '无名')) if a else '%-12s' % '————'
            fb = ('%-12s' % (lb.get(b['pin']) or '无名')) if b else '%-12s' % '————'
            flag = ''
            if not a or not b:
                flag = '  ★只在一侧'
            elif la.get(a['pin']) != lb.get(b['pin']):
                flag = '  ★信号名不同'
            print('   (%4d,%4d)  我方:%-4s %s | 222:%-4s %s%s' % (
                k[0], k[1],
                '%s,%s' % a['pin'] if a else '-', fa,
                '%s,%s' % b['pin'] if b else '-', fb, flag))
        print()
        print('appear 图形一致:', sa == sb)
