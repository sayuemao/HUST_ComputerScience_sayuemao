# -*- coding: utf-8 -*-
"""trace_cmp.py —— 逐列对拍两份 PinTrace 轨迹（改前 vs 改后）

用法:
    python trace_cmp.py <旧轨迹.txt> <新轨迹.txt>

要点（踩坑换来的）:
  ★ PinTrace 每次输出的**列顺序是随机的** -> 必须按列名对齐，不能按列号。
  ★ PinTrace 的**输出文件编码随调用环境在 UTF-8 / GBK 之间漂移**（同样一条命令，
    这次写出 UTF-8，下次可能写 GBK）-> 读文件时先 utf-8 严格解码，失败再退 gbk。
  ★ 同名重复列（PinTrace 里 IRA/IR2/IRC/IR3/IR1 等会重名）按出现顺序加 #2/#3 去重。

判定口径:
  外科手术式修改的验收标准 = 期望的那一列在期望的拍次变化，其余全列 0 差异。
"""
import sys
import os
from collections import defaultdict


def norm(hdr):
    """列名去重（同名加 #2 #3 ...）"""
    seen, out = {}, []
    for h in hdr:
        seen[h] = seen.get(h, 0) + 1
        out.append(h if seen[h] == 1 else '%s#%d' % (h, seen[h]))
    return out


def _read_text(p):
    b = open(p, 'rb').read()
    for enc in ('utf-8', 'gbk'):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            continue
    return b.decode('utf-8', 'replace')


def load(p):
    lines = _read_text(p).splitlines()
    hdr, rows = None, {}
    for l in lines:
        if l.startswith('tick'):
            hdr = l.split()
            continue
        if hdr and l and l[0].isdigit():
            tok = l.split()
            if len(tok) >= len(hdr):
                rows[int(tok[0])] = tok[:len(hdr)]
    return hdr, rows


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    a, b = sys.argv[1], sys.argv[2]
    for p in (a, b):
        if not os.path.exists(p):
            print('找不到文件: %s' % p)
            return 1
    ha, ra = load(a)
    hb, rb = load(b)
    ha, hb = norm(ha), norm(hb)
    print('旧: %s  (%d 拍)  列=%d' % (os.path.basename(a), len(ra), len(ha)))
    print('新: %s  (%d 拍)  列=%d' % (os.path.basename(b), len(rb), len(hb)))
    sa, sb = set(ha), set(hb)
    if sa != sb:
        print('!! 列名集合不同  旧多: %s  新多: %s' % (sorted(sa - sb), sorted(sb - sa)))
        return 2
    idx_a = {n: i for i, n in enumerate(ha)}
    idx_b = {n: i for i, n in enumerate(hb)}
    ticks = sorted(set(ra) | set(rb))
    diffs = defaultdict(list)
    for t in ticks:
        if t not in ra or t not in rb:
            diffs['<缺拍>'].append((t, '-', '-'))
            continue
        for name in ha:
            x, y = ra[t][idx_a[name]], rb[t][idx_b[name]]
            if x != y:
                diffs[name].append((t, x, y))
    if not diffs:
        print('\n== 完全一致（0 差异）==')
        return 0

    # 把差异列按"变化拍数"降序，聚焦主要变化
    print('\n== 有差异的列 ==')
    for name, lst in sorted(diffs.items(), key=lambda kv: -len(kv[1])):
        print('  %-14s %d 处' % (name, len(lst)))

    xs = sorted({t for lst in diffs.values() for (t, _, _) in lst if isinstance(t, int)})
    print('\n== 差异拍汇总（共 %d 拍；Tick->平台 CLKs = ceil(tick/2)）===' % len(xs))
    pi = [n for n in ('PC', 'IR', 'RegWrite', 'RDin', 'IE', 'MemWrite', 'MDin', 'LedData')
          if n in idx_a]
    for t in xs:
        line = '  tick %-5d CLKs=0x%02x  ' % (t, (t + 1) // 2)
        line += '  '.join('%s: %s -> %s' % (n, ra[t][idx_a[n]], rb[t][idx_b[n]]) for n in pi)
        print(line)
    print('\n== 明细（前 60 条）==')
    k = 0
    for name, lst in sorted(diffs.items(), key=lambda kv: -len(kv[1])):
        for (t, x, y) in lst:
            print('  tick %-5d %-14s %s -> %s' % (t, name, x, y))
            k += 1
            if k >= 60:
                return 0
    return 0


if __name__ == '__main__':
    sys.exit(main())
