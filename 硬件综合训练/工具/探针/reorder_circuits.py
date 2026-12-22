# -*- coding: utf-8 -*-
"""
把 .circ 里的 <circuit> 块按"参考文件的顺序"重排（块的字节内容一字不动，只换位置）。
用法: reorder_circuits.py <目标.circ> <参考.circ> [输出.circ]
规则：按参考文件里出现的顺序排列目标文件的电路；目标里参考没有的电路，保持原有相对顺序追加在末尾。
"""
import os, re, sys

TARGET = sys.argv[1]
REF = sys.argv[2]
OUT = sys.argv[3] if len(sys.argv) > 3 else TARGET


def blocks(x):
    """返回 [(name, start, end)]，按文件中出现顺序"""
    res = []
    for m in re.finditer(r'<circuit name="([^"]*)">', x):
        n = m.group(1)
        i = m.start()
        j = x.index("</circuit>", i) + len("</circuit>")
        res.append((n, i, j))
    return res


def main():
    tx = open(TARGET, "rb").read().decode("utf-8")
    rx = open(REF, "rb").read().decode("utf-8")
    tb = blocks(tx)
    order_ref = [n for n, _, _ in blocks(rx)]
    cur = [n for n, _, _ in tb]

    # 目标：参考顺序在前，多出来的按原相对关系跟在后面
    head = [n for n in order_ref if n in cur]
    tail = [n for n in cur if n not in order_ref]
    want = head + tail

    print("目标文件当前顺序 :", cur)
    print("参考文件顺序     :", order_ref)
    print("目标新顺序       :", want)
    if cur == want:
        print("已经一致，无需改动")
        return

    # 取出每个块的原始文本（含块前的前导空白）
    parts = {}
    for n, i, j in tb:
        s = i
        while s > 0 and tx[s - 1] in "\r\n":
            s -= 1
        parts[n] = tx[s:j]

    first = min(i for _, i, _ in tb)
    last = max(j for _, _, j in tb)
    nl = "\r\n" if "\r\n" in tx[:2000] else "\n"
    rebuilt = nl.join(parts[n] for n in want)
    newx = tx[:first] + rebuilt + tx[last:]

    # 自检：每个块的内容必须一字未变（只换位置）
    def by_name(y):
        return {n: y[i:j] for n, i, j in blocks(y)}

    ba, bb = by_name(tx), by_name(newx)
    assert set(ba) == set(bb), "电路集合变了"
    same = all(ba[n] == bb[n] for n in ba)
    print("自检 每个块内容未变 :", same)
    assert same, "有块内容被改动，已中止"

    open(OUT, "wb").write(newx.encode("utf-8"))
    print("写出", OUT, "| 字节 %d -> %d" % (len(tx.encode()), len(newx.encode())))


if __name__ == "__main__":
    main()
