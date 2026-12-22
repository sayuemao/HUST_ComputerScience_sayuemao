# -*- coding: utf-8 -*-
"""
把 .hex 装进 .circ 里所有 ROM 的 contents 块（所有电路）。
用法: python set_rom_global.py <in.circ> <file.hex> <out.circ>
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
    words = read_hex_words(hexf)
    raw = open(src, "rb").read()
    EOL = "\r\n" if b"\r\n" in raw else "\n"
    xml = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")

    lines = []
    for i in range(0, len(words), 8):
        lines.append(" ".join(words[i:i + 8]))
    body = "\n".join(lines) + "\n"

    pat = re.compile(r'(<comp lib="\d+" loc="\([0-9]+,[0-9]+\)" name="ROM">.*?<a name="contents">addr/data: \d+ \d+\n)(.*?)(</a>)', re.S)
    n = [0]
    def repl(m):
        n[0] += 1
        return m.group(1) + body + m.group(3)
    new = pat.sub(repl, xml)
    print("ROM blocks replaced:", n[0])
    if EOL == "\r\n":
        new = new.replace("\n", "\r\n")
    open(dst, "wb").write(new.encode("utf-8"))
    print("WROTE %s  (%d words)" % (dst, len(words)))


if __name__ == "__main__":
    main()
