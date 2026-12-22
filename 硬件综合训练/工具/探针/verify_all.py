# -*- coding: utf-8 -*-
"""
对拍验证: 把各测试用例装进指定 .circ, 跑到停机, 输出 周期数 + LedData(数码管)。
用法: python verify_all.py <target.circ> [标签]
"""
import os, re, subprocess, sys

WS = r"C:\Users\rui\Desktop\暂时使用\硬件综合训练"
EX = os.path.dirname(os.path.abspath(__file__))
LX = os.path.join(EX, "_lx")
PY = sys.executable
CASES = os.path.join(WS, "5_测试用例")

# 用例 -> (hex文件, 期望LedData, 期望指令数)
TESTS = [
    ("BGE",       "BGE.hex",                 "00000000", 83),
    ("LHU",       "LHU.hex",                 "0000C0BF", 324),
    ("AUIPC",     "AUIPC.hex",               "00430074", None),
    ("SLTIU",     "SLTIU.hex",               "00001949", None),
    ("benchmark", "risc-v-benchmark_ccab.hex", "00000038", 1546),
]

def main():
    target = sys.argv[1]
    label = sys.argv[2] if len(sys.argv) > 2 else os.path.basename(target)
    print("=" * 78)
    print("目标文件: %s" % label)
    print("=" * 78)
    allok = True
    for name, hexf, exp, expcyc in TESTS:
        hx = os.path.join(CASES, hexf)
        if not os.path.exists(hx):
            print("  [跳过] %-10s 缺 %s" % (name, hexf)); continue
        dst = os.path.join(EX, "_v_%s.circ" % name)
        subprocess.run([PY, os.path.join(EX, "set_rom.py"), target, hx, dst],
                       capture_output=True, check=True)
        r = subprocess.run(["java", "-cp", ".;../cs3410.jar", "RunSim", dst, "6000"],
                           cwd=LX, capture_output=True, text=True,
                           encoding="gbk", errors="replace")
        out = r.stdout
        mled = re.search(r"LedData\(数码管\) = (\S+)", out)
        mcyc = re.search(r"总周期数计数 = (\S+)", out)
        led = mled.group(1) if mled else "??"
        cyc = mcyc.group(1) if mcyc else "??"

        def norm(t):
            return t.lower().replace("0x", "").lstrip("0").upper() or "0"

        okl = (norm(led) == norm(exp))
        okc = (expcyc is None) or (int(cyc, 16) == expcyc)
        ok = okl and okc
        allok = allok and ok
        tag = "PASS" if ok else "FAIL"
        print("  [%s] %-10s  LedData=%-12s (期望 %-10s)  指令数=%-6s (期望 %s)"
              % (tag, name, led, exp, cyc, expcyc if expcyc else "-"))
    print("-" * 78)
    print("总体: %s" % ("全部通过 ✔" if allok else "存在失败 ✘"))
    return 0 if allok else 1

if __name__ == "__main__":
    sys.exit(main())
