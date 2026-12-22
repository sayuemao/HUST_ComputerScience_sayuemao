# -*- coding: utf-8 -*-
"""
双份对拍: 同一批测试用例分别跑 原始电路 与 修正电路, 比较 停机/LedData/指令数。
除 BGE 外应完全一致; BGE 在原始版应"不停机"。
用法: python compare_all.py <orig.circ> <fixed.circ>
"""
import os, re, subprocess, sys

WS = r"C:\Users\rui\Desktop\暂时使用\硬件综合训练"
EX = os.path.dirname(os.path.abspath(__file__))
LX = os.path.join(EX, "_lx")
PY = sys.executable
CASES = os.path.join(WS, "5_测试用例")

HEXES = [
    "AUIPC.hex", "BGE.hex", "LHU.hex", "SLTIU.hex",
    "risc-v-B指令测试.hex", "risc-v-JMP测试.hex",
    "risc-v-benchmark_ccab.hex", "risc-v-移位测试.hex",
]

MAXTICK = 6000


def run(target, tag, hexf):
    hx = os.path.join(CASES, hexf)
    if not os.path.exists(hx):
        return None
    dst = os.path.join(EX, "_c_%s_%s.circ" % (tag, hexf.replace(".hex", "")))
    subprocess.run([PY, os.path.join(EX, "set_rom.py"), target, hx, dst],
                   capture_output=True, check=True)
    r = subprocess.run(["java", "-cp", ".;../cs3410.jar", "RunSim", dst, str(MAXTICK)],
                       cwd=LX, capture_output=True, text=True, encoding="gbk", errors="replace")
    o = r.stdout
    led = re.search(r"LedData\(数码管\) = (\S+)", o)
    cyc = re.search(r"总周期数计数 = (\S+)", o)
    st = re.search(r"周期数稳定于拍 = (\S+)", o)
    halted = bool(st and st.group(1).isdigit() or (st and st.group(1)[0].isdigit()))
    return (led.group(1) if led else "??",
            cyc.group(1) if cyc else "??",
            "YES" if halted else "no(未停)")


def main():
    orig, fixed = sys.argv[1], sys.argv[2]
    print("=" * 92)
    print("%-28s | %-24s | %-24s | 判定" % ("测试用例", "原始版", "修正版"))
    print("-" * 92)
    diffs = 0
    for h in HEXES:
        a = run(orig, "orig", h)
        b = run(fixed, "fix", h)
        if a is None or b is None:
            print("%-28s | (缺文件)" % h); continue
        same = (a == b)
        if not same:
            diffs += 1
        print("%-28s | %-11s %-5s %-6s | %-11s %-5s %-6s | %s"
              % (h.replace(".hex", ""), a[0], a[1], a[2], b[0], b[1], b[2],
                 "一致" if same else "★不同(预期: BGE/LHU)"))
    print("-" * 92)
    print("不同的用例数: %d  (只应为 BGE + LHU = 2 个)" % diffs)


if __name__ == "__main__":
    main()
