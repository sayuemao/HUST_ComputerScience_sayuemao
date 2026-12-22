# -*- coding: utf-8 -*-
"""
把 .hex 程序装进 .circ 里指定坐标的指令存储器 ROM。
用法: python set_rom_at.py <in.circ> <file.hex> <out.circ> <x,y>
"""
import re, sys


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
    loc = sys.argv[4] if len(sys.argv) > 4 else "440,520"
    x, y = loc.split(",")
    words = read_hex_words(hexf)
    raw = open(src, "rb").read()
    EOL = "\r\n" if b"\r\n" in raw else "\n"
    xml = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")

    pat = (r'(<comp lib="\d+" loc="\(' + re.escape(x) + r',' + re.escape(y) +
           r'\)" name="ROM">.*?<a name="contents">addr/data: 10 32\n)(.*?)(</a>)')
    m = re.search(pat, xml, re.S)
    if not m:
        raise SystemExit("ROM(%s) contents block not found" % loc)

    lines = []
    for i in range(0, len(words), 8):
        lines.append(" ".join(words[i:i + 8]))
    body = "\n".join(lines) + "\n"

    new = xml[:m.start(2)] + body + xml[m.end(2):]
    if EOL == "\r\n":
        new = new.replace("\n", "\r\n")
    open(dst, "wb").write(new.encode("utf-8"))
    print("WROTE %s  ROM@(%s)  %d words from %s" % (dst, loc, len(words), hexf))


if __name__ == "__main__":
    main()
