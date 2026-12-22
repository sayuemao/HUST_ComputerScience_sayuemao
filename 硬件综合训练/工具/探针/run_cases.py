# -*- coding: utf-8 -*-
"""跑某个文件/电路上的一组用例，输出每例的最终数码管值 + 统计。
用法: run_cases.py <circ> <电路名> <ticks> <标签:hex相对路径> ...
"""
import subprocess, sys, os, re

BASE = r"C:\Users\rui\Desktop\暂时使用\硬件综合训练"
LX = os.path.join(BASE, r'工具\探针\_lx')
JAVA = 'java'
CP = '.;../cs3410.jar'

circ = sys.argv[1]
cname = sys.argv[2]
ticks = sys.argv[3]
cases = sys.argv[4:]

for case in cases:
    lab, rel = case.split(':', 1)
    hexp = os.path.join(BASE, rel)
    p = subprocess.run([JAVA, '-Dfile.encoding=UTF-8', '-cp', CP, 'IdealSim', circ, hexp, ticks, cname],
                       cwd=LX, capture_output=True, encoding='gbk', errors='replace', timeout=1800)
    out = p.stdout or ''
    hdr = None
    rows = []
    for ln in out.splitlines():
        if ln.startswith('tick'):
            hdr = ln.split('\t')
        f = ln.rstrip('\r\n').split('\t')
        if f and f[0].strip().isdigit():
            rows.append(f)
    if not hdr or not rows:
        print('%-10s 无数据: %s' % (lab, (out[:200] if out else p.stderr[:200])))
        continue
    last = rows[-1]
    d = dict(zip(hdr, last))
    led = d.get('LedData', '?')
    extra = ''
    for k in ['总周期数', '插入气泡数', '无条件分支数', '条件分支成功数']:
        if k in d:
            extra += ' %s=%s' % (k, d[k])
    print('%-22s LedData=%-12s%s' % (lab, led, extra), flush=True)
