# -*- coding: utf-8 -*-
"""beauty_apply.py — 三子电路「零风险显示层」美化（字节级、可审计、分批）

只允许改：Text 的 loc / font / halign、删除空文本 Text、Tunnel 的 facing。
绝不改：器件 loc、wire、ROM、顶层引脚、其它 22 个电路段。

用法：
  python beauty_apply.py B1            # dry-run，只打印将改什么
  python beauty_apply.py B1 --apply    # 落盘（自动先备份工作副本）
  python beauty_apply.py B2 --apply
  python beauty_apply.py all --apply   # B1 + B2 依次落盘

改盘一律 bytes 读 → decode('utf-8') → 字符串替换 → encode('utf-8') → bytes 写，
文件是纯 CRLF（已验 bareLF=0），字符串操作不会破坏换行。
"""
import os
import re
import sys
import shutil

BASE = "<WORKSPACE>"
CIRC = BASE + "/1_电路_在用/cpu21_riscv_final_美化_三子电路_工作中.circ"
BAKDIR = BASE + "/3_调试_可删"

NAMES = {
    "A": "◇单周期+多级中断",
    "B": "◇流水线中断",
    "C": "◇动态预测流水线",
}


def t(c, loc, x=None, y=None, font=None, halign=None, delete=False):
    return dict(c=c, loc=loc, x=x, y=y, font=font, halign=halign, delete=delete)


def col(c, loc, x, y, font="SansSerif plain 10"):
    """译码标签列：统一 x / 20px 网格 y / 10 号字"""
    return t(c, loc, x=x, y=y, font=font)


PLANS = {
    # ---------- 批次 1：A 多级中断 ----------
    "B1": [
        t("A", (531, 295), delete=True),          # 空文本
        t("A", (539, 300), delete=True),          # 空文本
        # 译码标签列一（x=530, y=220..300, 10 号字）
        col("A", (536, 215), 530, 220),           # JAL
        col("A", (538, 235), 530, 240),           # JALR
        col("A", (534, 262), 530, 260),           # URET
        col("A", (539, 283), 530, 280),           # LHU
        col("A", (534, 301), 530, 300),           # CSR
        # 译码标签列二（x=630, y=220..340）
        col("A", (616, 214), 630, 220),           # Beq
        col("A", (616, 245), 630, 240),           # Bne
        col("A", (635, 265), 630, 260),           # MemToReg
        col("A", (631, 285), 630, 280),           # MemWrite（原压控制器）
        col("A", (622, 306), 630, 300),           # AluOP
        col("A", (626, 325), 630, 320),           # AluSrc
        col("A", (629, 345), 630, 340),           # RegWrite
        # 3 处压 Splitter 的字段标签右移
        col("A", (505, 453), 540, 450),           # rs1
        col("A", (506, 574), 540, 570),           # rd
        col("A", (524, 672), 550, 670),           # U指令
        # 说明栏标题层级统一（bold 14 -> bold 12）
        t("A", (1882, 19), font="Dialog bold 12"),
        t("A", (1882, 99), font="Dialog bold 12"),
        # 分区大标题 y 微调成两条整齐标题带（每处位移 <=24px）
        t("A", (3961, 654), y=660),
        t("A", (3114, 671), y=660),
        t("A", (3564, 684), y=660),
        t("A", (2620, 1032), y=1040),
        t("A", (3630, 1037), y=1040),
        t("A", (3034, 1043), y=1040),
    ],
    # ---------- 批次 2：B / C 译码列 + 标题对齐 ----------
    "B2": [
        # B 译码标签列一
        col("B", (896, 675), 900, 680),           # JAL
        col("B", (898, 693), 900, 700),           # blt
        col("B", (899, 711), 900, 720),           # JALR
        col("B", (899, 729), 900, 740),           # URET
        col("B", (888, 747), 900, 760),           # lhu
        # B 译码标签列二
        col("B", (976, 674), 990, 680),           # Beq
        col("B", (976, 704), 990, 700),           # Bne
        col("B", (995, 725), 990, 720),           # MemToReg
        col("B", (991, 745), 990, 740),           # MemWrite（原压控制器）
        col("B", (982, 766), 990, 760),           # AluOP
        col("B", (986, 785), 990, 780),           # AluSrcB
        col("B", (989, 805), 990, 800),           # RegWrite
        col("B", (988, 841), 990, 820),           # S_Type
        # C 译码标签列一
        col("C", (896, 675), 900, 680),           # JAL
        col("C", (898, 689), 900, 700),           # blt
        col("C", (899, 704), 900, 720),           # JALR
        col("C", (899, 725), 900, 740),           # URET
        col("C", (888, 739), 900, 760),           # lhu
        # C 译码标签列二
        col("C", (976, 674), 990, 680),           # Beq
        col("C", (976, 704), 990, 700),           # Bne
        col("C", (995, 725), 990, 720),           # MemToReg
        col("C", (991, 745), 990, 740),           # MemWrite（原压控制器）
        col("C", (982, 766), 990, 760),           # AluOP
        col("C", (986, 785), 990, 780),           # AluSrcB
        col("C", (989, 805), 990, 800),           # RegWrite
        col("C", (988, 841), 990, 820),           # S_Type
        # C 预测区 4 个编号标题统一到 y=1860 + bold 12（④ 同时脱离压器件位置）
        t("C", (330, 1962), y=1860, font="Dialog bold 12"),
        t("C", (830, 1860), font="Dialog bold 12"),
        t("C", (1010, 1860), font="Dialog bold 12"),
        t("C", (610, 2112), y=1860, font="Dialog bold 12"),
        # B 下半部 8 个编号标题统一字号（位置不动，避免碰 EPC 栈区隧道）
        t("B", (300, 2448), font="Dialog bold 12"),
        t("B", (830, 2652), font="Dialog bold 12"),
        t("B", (1440, 2652), font="Dialog bold 12"),
        t("B", (180, 2880), font="Dialog bold 12"),
        t("B", (830, 2990), font="Dialog bold 12"),
        t("B", (1240, 2950), font="Dialog bold 12"),
        t("B", (600, 3258), font="Dialog bold 12"),
        t("B", (820, 3558), font="Dialog bold 12"),
    ],
}


COMP_RE_TMPL = r'<comp[^>]*loc="\(%d,%d\)"[^>]*>[\s\S]*?</comp>'


def auto_tunnel_font(s, verbose=True):
    """B3：把「扎堆 / 与 Text 压字」的隧道标签降到 9 号（labelfont 纯显示属性）。

    扎堆判据：同列相邻 y<20px 或同行相邻 x<20px；或与任一 Text 包围盒相交。
    位置、facing、label、width 一律不动 —— label 是同名隧道的互连键，绝不能改。
    """
    starts = [(m.start(), m.group(1)) for m in re.finditer(r'<circuit name="([^"]+)"', s)]
    bounds = []
    for i, (pos, nm) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(s)
        bounds.append((pos, end, nm))

    def fontsize(font):
        mm = re.search(r'(\d+)\s*$', font or '')
        return int(mm.group(1)) if mm else 12

    def tbox(t):
        x, y = t['loc']
        L = len(t['label']) * 7.2 * (fontsize(t['font']) / 12.0) + 8
        f = t['facing']
        if f == 'west':
            return (x - L, y - 10, x + 6, y + 10)
        if f == 'east':
            return (x - 6, y - 10, x + L, y + 10)
        if f == 'north':
            return (x - 10, y - L, x + 10, y + 6)
        return (x - 10, y, x + 10, y + L)

    def xbox(t):
        x, y, font, txt, hal = t
        k = fontsize(font) / 12.0
        w = sum((14 if ord(c) > 127 else 7.5) * k for c in txt)
        h = 14 * k
        if hal == 'center':
            return (x - w / 2, y - h, x + w / 2, y)
        if hal == 'left':
            return (x, y - h, x + w, y)
        return (x - w, y - h, x, y)

    def hit(a, b):
        return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])

    total = 0
    for cname, target in NAMES.items():
        hh = [b for b in bounds if b[2] == target]
        assert len(hh) == 1
        a0, b0, _ = hh[0]
        seg = s[a0:b0]
        tuns, texts = [], []
        for m in re.finditer(r'<comp[^>]*loc="\((\d+),(\d+)\)"[^>]*>[\s\S]*?</comp>', seg):
            blk = m.group(0)
            attrs = dict(re.findall(r'<a name="([^"]+)" val="([^"]*)"', blk))
            x, y = int(m.group(1)), int(m.group(2))
            if 'name="Tunnel"' in blk:
                tuns.append(dict(loc=(x, y), label=attrs.get('label', ''),
                                 facing=attrs.get('facing', 'east'),
                                 font=attrs.get('labelfont', 'Dialog plain 12'),
                                 start=m.start(), end=m.end(), raw=blk))
            elif 'name="Text"' in blk or 'lib="6"' in blk:
                texts.append((x, y, attrs.get('font', ''), attrs.get('text', ''),
                              attrs.get('halign', 'center')))
        mark = set()
        byx, byy = {}, {}
        for i, t in enumerate(tuns):
            byx.setdefault(t['loc'][0], []).append((t['loc'][1], i))
            byy.setdefault(t['loc'][1], []).append((t['loc'][0], i))
        for arr in list(byx.values()) + list(byy.values()):
            arr.sort()
            for j in range(len(arr) - 1):
                if arr[j + 1][0] - arr[j][0] < 20:
                    mark.add(arr[j][1])
                    mark.add(arr[j + 1][1])
        xb = [xbox(t) for t in texts]
        for i, t in enumerate(tuns):
            tb = tbox(t)
            if any(hit(tb, q) for q in xb):
                mark.add(i)
        edits = []
        for i in sorted(mark):
            t = tuns[i]
            if t['font'].endswith('plain 9'):
                continue
            nb, n = replace_attr(t['raw'], 'labelfont', 'SansSerif plain 9')
            if n != 1:
                raise RuntimeError('labelfont missing %s %s' % (cname, t['loc']))
            edits.append((t['start'], t['end'], nb))
        for st, en, nb in sorted(edits, key=lambda e: -e[0]):
            seg = seg[:st] + nb + seg[en:]
        s = s[:a0] + seg + s[b0:]
        total += len(edits)
        if verbose:
            print('  %s: tunnels=%d texts=%d marked=%d labelfont->9=%d' %
                  (cname, len(tuns), len(texts), len(mark), len(edits)))
    return s, total


def replace_attr(block, key, value):
    pat = r'(<a name="%s" val=")[^"]*(" */>)' % key
    new, n = re.subn(pat, lambda m: m.group(1) + value + m.group(2), block, count=1)
    if n != 1:
        pat2 = r'(<a name="%s" val=")[^"]*("/>)' % key
        new, n = re.subn(pat2, lambda m: m.group(1) + value + m.group(2), block, count=1)
    return new, n


def apply_batch(s, batch, verbose=True):
    starts = [(m.start(), m.group(1)) for m in re.finditer(r'<circuit name="([^"]+)"', s)]
    bounds = []
    for i, (pos, nm) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(s)
        bounds.append((pos, end, nm))

    # 按电路分组，段内从后往前替换，避免偏移失效
    byc = {}
    for item in batch:
        byc.setdefault(item["c"], []).append(item)

    total = 0
    for cname, items in byc.items():
        target = NAMES[cname]
        hit = [b for b in bounds if b[2] == target]
        if len(hit) != 1:
            raise RuntimeError("circuit segment not unique: %s -> %d" % (target, len(hit)))
        a, b, _ = hit[0]
        seg = s[a:b]
        edits = []
        for it in items:
            x, y = it["loc"]
            m = re.search(COMP_RE_TMPL % (x, y), seg)
            if not m:
                raise RuntimeError("MISSING %s @(%d,%d)" % (cname, x, y))
            block = m.group(0)
            if 'name="Text"' not in block and 'lib="6"' not in block:
                raise RuntimeError("NOT A TEXT %s @(%d,%d): %s" % (cname, x, y, block[:120]))
            if it["delete"]:
                newblock = ""
                # 连同尾随换行一起删（纯 CRLF 文件）
                tail = ""
                if seg[m.end():m.end() + 2] == "\r\n":
                    tail = "\r\n"
                edits.append((m.start(), m.end() + len(tail), newblock, it, "DELETE"))
                continue
            nb = block
            nx = it["x"] if it["x"] is not None else x
            ny = it["y"] if it["y"] is not None else y
            nb, n = re.subn(r'loc="\(-?\d+,-?\d+\)"', 'loc="(%d,%d)"' % (nx, ny), nb, count=1)
            if n != 1:
                raise RuntimeError("loc replace failed %s @(%d,%d)" % (cname, x, y))
            if it["font"]:
                nb, n = replace_attr(nb, "font", it["font"])
                if n != 1:
                    raise RuntimeError("font replace failed %s @(%d,%d)" % (cname, x, y))
            if it["halign"]:
                nb, n = replace_attr(nb, "halign", it["halign"])
                if n != 1:
                    raise RuntimeError("halign replace failed %s @(%d,%d)" % (cname, x, y))
            edits.append((m.start(), m.end(), nb, it, "EDIT"))
        for st, en, nb, it, kind in sorted(edits, key=lambda e: -e[0]):
            seg = seg[:st] + nb + seg[en:]
            total += 1
            if verbose:
                print("  %-6s %s @(%d,%d) -> %s" %
                      (kind, cname, it["loc"][0], it["loc"][1],
                       "removed" if kind == "DELETE" else
                       "(%s,%s) font=%s" % (it["x"], it["y"], it["font"] or "-")))
        s = s[:a] + seg + s[b:]
    return s, total


def main():
    which = sys.argv[1]
    do_apply = "--apply" in sys.argv
    batches = list(PLANS.keys()) if which == "all" else [which]
    for bn in batches:
        if bn not in PLANS and bn != "B3":
            raise SystemExit("unknown batch %s" % bn)

    raw = open(CIRC, "rb").read()
    before_md5 = __import__("hashlib").md5(raw).hexdigest()
    s = raw.decode("utf-8")
    orig = s
    n_total = 0
    for bn in batches:
        tag = "auto tunnel-font" if bn == "B3" else "%d items" % len(PLANS[bn])
        print("=== batch %s (%s) ===" % (bn, tag))
        if bn == "B3":
            s, n = auto_tunnel_font(s)
        else:
            s, n = apply_batch(s, PLANS[bn])
        n_total += n
    print("TOTAL EDITS:", n_total)

    # 硬断言：只有三个目标电路段变了，其余 22 段字节不变
    def segmap(text):
        out = {}
        for m in re.finditer(r'<circuit name="([^"]+)"', text):
            out.setdefault(m.group(1), []).append(m.start())
        return out
    sm0, sm1 = segmap(orig), segmap(s)
    assert set(sm0) == set(sm1) and len(sm0) == 25, "circuit set changed"
    changed = [n for n in sm0 if
               orig[sm0[n][0]:sm0[n][0] + 200] != s[sm1[n][0]:sm1[n][0] + 200]]
    # 更严格：比较每个电路段的完整内容
    def segments(text):
        ms = list(re.finditer(r'<circuit name="([^"]+)"', text))
        return [(m.group(1), text[m.start(): ms[i + 1].start() if i + 1 < len(ms) else len(text)])
                for i, m in enumerate(ms)]
    s0, s1 = segments(orig), segments(s)
    changed = [s0[i][0] for i in range(len(s0)) if s0[i][1] != s1[i][1]]
    print("CHANGED CIRCUITS:", changed)
    assert set(changed) <= set(NAMES.values()), "OUT OF SCOPE: %s" % changed
    expect = set()
    for bn in batches:
        if bn == "B3":
            expect |= set(NAMES.values())
        else:
            expect |= {p["c"] for p in PLANS[bn]}
    assert len(changed) == len(expect), "changed circuit count mismatch: %s vs %s" % (changed, expect)

    crlf = s.count("\r\n")
    bare = s.count("\n") - crlf
    print("CRLF=%d bareLF=%d  chars=%d->%d" % (crlf, bare, len(orig), len(s)))
    assert bare == 0, "bare LF introduced"

    if do_apply:
        bak = BAKDIR + "/_bak_美化_%s_前.circ" % ("_".join(batches))
        shutil.copyfile(CIRC, bak)
        out = s.encode("utf-8")
        open(CIRC, "wb").write(out)
        print("WROTE", CIRC, len(out), "bytes  md5",
              __import__("hashlib").md5(out).hexdigest(), " (was", before_md5 + ")")
        print("BACKUP", bak)
    else:
        print("DRY RUN ONLY — nothing written")


if __name__ == "__main__":
    main()
