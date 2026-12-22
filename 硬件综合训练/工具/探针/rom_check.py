# -*- coding: utf-8 -*-
"""rom_check.py —— 交付前铁律：验证「嵌入式 ROM 内容 == 目标 hex」（逐词 diff）

ROM 内容存在 <comp name="ROM"> 的 <a name="contents"> 子元素文本里（**不是** val 属性）。
必须先按 <circuit name="..."> 分段，否则会误命中另一段里同坐标的元件。

用法:
    python rom_check.py <circ> [<hex> ...]

  - 不带 hex：列出该文件里**每个电路**的 ROM 实例、词数、word0/last。
  - 带 hex ：把每个 ROM 与目标 hex 逐词 diff，报出差异词数与首个差异位置。

★ 为什么这是铁律闸门：用外部 hex 跑仿真时，**外部 hex 会覆盖嵌入式 ROM**，
  所以"离线对拍 0 差异" ≠ "交付件正确"。只有这一步才能证明交付件里的 ROM 就是目标程序。
"""
import re
import sys
import os


def circuits(text):
    """按 <circuit name="..."> 切段，返回 [(name, segment)]"""
    out = []
    for m in re.finditer(r'<circuit name="([^"]*)"\s*>', text):
        s = m.start()
        e = text.find('<circuit name="', m.end())
        if e < 0:
            e = text.find('</project>', m.end())
        if e < 0:
            e = len(text)
        out.append((m.group(1), text[s:e]))
    return out


def load_hex(p):
    words = []
    for l in open(p, encoding='utf-8', errors='ignore'):
        l = l.strip()
        if not l or l.startswith('v2.0') or l.startswith('addr/'):
            continue
        words += l.split()
    return [int(x, 16) for x in words]


def roms_of(seg):
    """返回 [((x,y), [word...])]"""
    out = []
    for m in re.finditer(r'<comp lib="\d+" loc="\((-?\d+),(-?\d+)\)" name="ROM"\s*>', seg):
        e = seg.find('</comp>', m.end())
        body = seg[m.end():e] if e >= 0 else seg[m.end():]
        cm = re.search(r'<a name="contents">(.*?)</a>', body, re.S)
        words = []
        if cm:
            for line in cm.group(1).split('\n'):
                line = line.strip()
                if not line or line.startswith('addr/'):
                    continue
                for tok in line.split():
                    try:
                        words.append(int(tok, 16))
                    except ValueError:
                        pass
        out.append(((int(m.group(1)), int(m.group(2))), words))
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    circ_path = sys.argv[1]
    txt = open(circ_path, 'rb').read().decode('utf-8', 'replace')

    targets = []
    for hp in sys.argv[2:]:
        if not os.path.exists(hp):
            print('!! 找不到 hex: %s（跳过）' % hp)
            continue
        targets.append((hp, load_hex(hp)))

    total = 0
    for name, seg in circuits(txt):
        rl = roms_of(seg)
        if not rl:
            continue
        print('电路 %s ：ROM 实例 %d 个' % (name, len(rl)))
        for (loc, w) in rl:
            total += 1
            print('  ROM @(%d,%d) 词数=%d  word0=%s  last=%s'
                  % (loc[0], loc[1], len(w),
                     hex(w[0]) if w else '-', hex(w[-1]) if w else '-'))
        for hp, tgt in targets:
            for (loc, w) in rl:
                n = min(len(w), len(tgt))
                bad = [i for i in range(n) if w[i] != tgt[i]]
                note = ('差异词 %d，首个 w%d: %s != %s'
                        % (len(bad), bad[0], hex(w[bad[0]]), hex(tgt[bad[0]]))) if bad else '✔ 完全一致'
                print('    vs %s (%d 词): 长度 %d/%d，%s'
                      % (os.path.basename(hp), len(tgt), len(w), len(tgt), note))
        print()
    if total == 0:
        print('（该文件里没找到 ROM 元件）')
    return 0


if __name__ == '__main__':
    sys.exit(main())
