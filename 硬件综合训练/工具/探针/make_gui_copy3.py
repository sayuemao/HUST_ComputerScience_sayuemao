# -*- coding: utf-8 -*-
"""生成"气泡流水线 GUI 验证"调试副本（不改交付文件）。
 1) <main> -> ◇气泡流水线（打开即停在该电路）
 2) ROM 已是 219 字 benchmark，无需改
 3) ◇气泡流水线 里加 总周期数 隧道 + Probe，放在数码管下方空白处
全程字节级读写（保留 CRLF/LF 混合）。
"""
import os, re
import xml.etree.ElementTree as ET

BASE = r"C:\Users\rui\Desktop\暂时使用\硬件综合训练"
SRC = os.path.join(BASE, r'0_交付\cpu21-riscv_气泡流水线.circ')
DST = os.path.join(BASE, r'3_调试_可删\气泡流水线_GUI验证.circ')

raw = open(SRC, 'rb').read()
print('源 %d bytes (CRLF=%d bareLF=%d)' % (len(raw), raw.count(b'\r\n'), raw.count(b'\n') - raw.count(b'\r\n')))

old_main = '<main name="◇单周期RISC-V"/>'.encode('utf-8')
assert raw.count(old_main) == 1
raw = raw.replace(old_main, '<main name="◇气泡流水线"/>'.encode('utf-8'), 1)
print('[1] <main> -> 气泡流水线')

root = ET.fromstring(raw.decode('utf-8'))
circ = next(c for c in root.findall('circuit') if c.get('name') == '◇气泡流水线')
locs, segs = [], []
for comp in circ.findall('comp'):
    m = re.match(r'\((-?\d+),(-?\d+)\)', comp.get('loc') or '')
    if m:
        locs.append((int(m.group(1)), int(m.group(2)), comp.get('name')))
for w in circ.findall('wire'):
    m1 = re.match(r'\((-?\d+),(-?\d+)\)', w.get('from') or '')
    m2 = re.match(r'\((-?\d+),(-?\d+)\)', w.get('to') or '')
    if m1 and m2:
        segs.append(tuple(int(v) for v in (m1.group(1), m1.group(2), m2.group(1), m2.group(2))))
print('   电路内 元件 %d, 导线 %d' % (len(locs), len(segs)))


def hit(a, b):
    ax0, ay0, ax1, ay1 = a; bx0, by0, bx1, by1 = b
    if ax0 == ax1 and by0 == by1:
        return bx0 <= ax0 <= bx1 and ay0 <= by0 <= ay1
    if ay0 == ay1 and bx0 == bx1:
        return ax0 <= bx0 <= ax1 and by0 <= ay0 <= by1
    if ay0 == ay1 and by0 == by1 and ay0 == by0:
        return not (ax1 < bx0 or bx1 < ax0)
    if ax0 == ax1 and bx0 == bx1 and ax0 == bx0:
        return not (ay1 < by0 or by1 < ay0)
    return False


cands = [(200, 205), (220, 205), (240, 205), (280, 205), (320, 205), (360, 205),
         (200, 235), (240, 235), (200, 265), (240, 265), (420, 205), (460, 205)]
chosen = None
for (x, y) in cands:
    x0, x1, y0, y1 = x - 20, x + 180, y - 14, y + 14
    bad = [l for l in locs if x0 <= l[0] <= x1 and y0 <= l[1] <= y1]
    n = sum(1 for s in segs if hit(s, (x0, y, x1, y)) or hit(s, (x, y0, x, y1)))
    ok = (not bad and n == 0)
    print('    %s (%d,%d) 元件%s 线%d' % ('OK  ' if ok else '占用', x, y, [b[2] for b in bad], n))
    if ok and chosen is None:
        chosen = (x, y)
assert chosen, '没有空位'
x, y = chosen
print('[3] 隧道@(%d,%d) + 导线 ->(%d,%d) + Probe' % (x, y, x + 40, y))

NL = b'\r\n'
ins = (b'    <wire from="(%d,%d)" to="(%d,%d)"/>' % (x, y, x + 40, y) + NL +
       b'    <comp lib="0" loc="(%d,%d)" name="Probe">' % (x + 40, y) + NL +
       b'      <a name="facing" val="west"/>' + NL +
       b'      <a name="radix" val="10unsigned"/>' + NL +
       b'      <a name="label" val=""/>' + NL +
       b'      <a name="labelloc" val="north"/>' + NL +
       b'      <a name="labelfont" val="Dialog plain 12"/>' + NL +
       b'      <a name="labelcolor" val="#000000"/>' + NL +
       b'    </comp>' + NL +
       b'    <comp lib="0" loc="(%d,%d)" name="Tunnel">' % (x, y) + NL +
       b'      <a name="facing" val="east"/>' + NL +
       b'      <a name="width" val="16"/>' + NL +
       b'      <a name="label" val="\xe6\x80\xbb\xe5\x91\xa8\xe6\x9c\x9f\xe6\x95\xb0"/>' + NL +
       b'      <a name="labelfont" val="Dialog plain 12"/>' + NL +
       b'    </comp>' + NL)

# 插到 ◇气泡流水线 电路末尾（</circuit> 之前）
i = raw.index('<circuit name="◇气泡流水线">'.encode('utf-8'))
j = raw.index('</circuit>'.encode('utf-8'), i)
raw = raw[:j] + ins + raw[j:]
open(DST, 'wb').write(raw)
print('已写出 %s (%d bytes)' % (DST, os.path.getsize(DST)))

r2 = ET.fromstring(open(DST, 'rb').read().decode('utf-8'))
print('校验 main =', r2.find('main').get('name'), '| 电路数 =', len(r2.findall('circuit')))
for c in r2.findall('circuit'):
    if c.get('name') == '◇气泡流水线':
        hd = [k for k in c.findall('comp') if k.get('name') == 'Hex Digit Display']
        pr = [k for k in c.findall('comp') if k.get('name') == 'Probe']
        print('   气泡电路: 数码管 %d 个, Probe %d 个' % (len(hd), len(pr)))
