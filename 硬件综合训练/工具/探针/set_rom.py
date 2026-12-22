# -*- coding: utf-8 -*-
"""
把 .hex 程序装进 .circ 的指令存储器 ROM（loc=(440,520), addrWidth=10, dataWidth=32）。

用法: python set_rom.py <in.circ> <file.hex> <out.circ>
"""
import re
import sys


def read_hex_words(path):
    words = []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.lower().startswith("v2.0") or line.startswith("#"):
            continue
        for tok in line.split():
            words.append(format(int(tok, 16), "X"))
    return words


def main():
    src, hexf, dst = sys.argv[1], sys.argv[2], sys.argv[3]
    words = read_hex_words(hexf)
    xml = open(src, encoding="utf-8").read()

    # 定位 ROM(440,520) 的 contents 块
    m = re.search(r'(<comp lib="\d+" loc="\(440,520\)" name="ROM">.*?<a name="contents">addr/data: 10 32\n)(.*?)(</a>)',
                  xml, re.S)
    if not m:
        raise SystemExit("ROM(440,520) contents block not found")

    # 每行 8 个字，格式和原文件一致
    lines = []
    for i in range(0, len(words), 8):
        lines.append(" ".join(words[i:i + 8]))
    body = "\n".join(lines) + "\n"

    new = xml[:m.start(2)] + body + xml[m.end(2):]
    open(dst, "w", encoding="utf-8").write(new)
    print("WROTE %s  (%d words from %s)" % (dst, len(words), hexf))


if __name__ == "__main__":
    main()
