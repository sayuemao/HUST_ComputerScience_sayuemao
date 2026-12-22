# -*- coding: utf-8 -*-
"""move_tunnel_safe.py — 安全调整「◇流水线中断」里 R1FOWARD 隧道的位置。

背景（2026-11-09 实测）：
  (190,501) 是 `重定向冲突检测逻辑` 子电路实例的隐式端口，隧道原本直接贴合在该点上。
  在 GUI 里拖动这个隧道时 Logisim 的 WireRepair 会自动补线，曾生成
  `(190,461)-(190,501)` —— 端点 461 离 10px 网格 1px，与隧道 (190,460) 差 1px，
  形成离格拐接，拖动即触发 WireRepair.doOverlaps 死循环（GUI 卡死），
  同时把两张网短接（T8Err ERROR 46）。

正解：**保留一根规整的水平/垂直桥接线**，一端固定接 (190,501) 端口，另一端放隧道。
  隧道因此可以自由换位置，网不断、无斜线、无 1px 离格拐接。

用法（不要在 GUI 里拖元件，用这个脚本改坐标）：
  python move_tunnel_safe.py <circ> <new_x> <new_y>            # dry-run
  python move_tunnel_safe.py <circ> <new_x> <new_y> --apply    # 落盘
  python move_tunnel_safe.py <circ> --list                      # 列出已实测安全落点

已实测 ERROR=0 的安全落点（T8Err 流水线中断）：
  (190,460) 当前值 / (190,430) / (190,410) / (150,501) / (230,501)
不安全的例子：(190,570) ERROR=78、(150,460) ERROR=46 —— 脚本会自动拦截并回滚。

落盘前自动：几何校验（10px 网格、无斜线/零长、路径不穿元件）+ T8Err ERROR=0，
任一不过就回滚，绝不留下坏文件。只改 `◇流水线中断` 段，字节级读写保 CRLF。
"""
import os
import re
import sys
import shutil
import hashlib
import subprocess

LX = "<WORKSPACE>/工具/探针/_lx"
CIRCUIT = "◇流水线中断"
LABEL = "R1FOWARD"
PORT = (190, 501)          # 隐式端口，固定，不能动
SAFE = [(190, 460), (190, 430), (190, 410), (150, 501), (230, 501)]
COMP_RE = re.compile(r'<comp\b.*?</comp>', re.S)


def split_circuit(s):
    ms = list(re.finditer(r'<circuit name="([^"]+)"', s))
    for i, m in enumerate(ms):
        if m.group(1) == CIRCUIT:
            return m.start(), (ms[i + 1].start() if i + 1 < len(ms) else len(s))
    raise RuntimeError("circuit not found: " + CIRCUIT)


def find_tunnel(seg):
    for m in COMP_RE.finditer(seg):
        blk = m.group(0)
        if 'name="Tunnel"' not in blk:
            continue
        if re.search(r'<a name="label" val="%s"/>' % re.escape(LABEL), blk):
            loc = re.search(r'loc="\((-?\d+),(-?\d+)\)"', blk)
            x, y = int(loc.group(1)), int(loc.group(2))
            # 只认靠近端口的那个实例（另一个在 x>1000，不是本次目标）
            if abs(x - PORT[0]) < 400 and abs(y - PORT[1]) < 300:
                return m.start(), m.end(), blk, (x, y)
    raise RuntimeError("target tunnel not found")


def bridge_wires(old, new):
    """返回 (要删除的 wire 文本列表, 要新增的 wire 文本列表)"""
    px, py = PORT

    def w(a, b):
        return '<wire from="(%d,%d)" to="(%d,%d)"/>' % (a[0], a[1], b[0], b[1])

    # 旧桥接线：以 old 与 PORT 为两端，水平或垂直
    deletions = set()
    if old[0] == px:
        deletions.add(w(old, PORT))
        deletions.add(w(PORT, old))
    elif old[1] == py:
        deletions.add(w(old, PORT))
        deletions.add(w(PORT, old))
    else:
        mid = (old[0], py)
        deletions.add(w(old, mid)); deletions.add(w(mid, old))
        deletions.add(w(mid, PORT)); deletions.add(w(PORT, mid))

    additions = []
    if new[0] == px and new[1] == py:
        raise RuntimeError("新位置不能就是端口本身")
    if new[0] == px:
        additions.append(w(new, PORT))
    elif new[1] == py:
        additions.append(w(new, PORT))
    else:
        mid = (new[0], py)
        additions.append(w(new, mid))
        additions.append(w(mid, PORT))
    return sorted(deletions), additions


def validate_geometry(additions, seg, vacated=None):
    """vacated = 即将腾空的坐标（隧道旧位置），不算障碍"""
    vacated = set(vacated or ())
    for t in additions:
        v = tuple(int(x) for x in re.findall(r'-?\d+', t))
        assert len(v) == 4, t
        horiz = v[1] == v[3]
        vert = v[0] == v[2]
        assert horiz != vert, "斜线或退化线: " + t
        assert (v[0], v[1]) != (v[2], v[3]), "零长线: " + t
        for n in v:
            assert n % 10 == 0 or n == PORT[1], "端点未落 10px 网格(端口 501 除外): " + t
        # 路径上不得有元件（端点除外）
        for cm in COMP_RE.finditer(seg):
            loc = re.search(r'loc="\((-?\d+),(-?\d+)\)"', cm.group(0))
            if not loc:
                continue
            x, y = int(loc.group(1)), int(loc.group(2))
            if (x, y) in ((v[0], v[1]), (v[2], v[3])) or (x, y) in vacated:
                continue
            if vert and x == v[0] and min(v[1], v[3]) < y < max(v[1], v[3]):
                raise RuntimeError("桥接线穿过元件 @(%d,%d): %s" % (x, y, t))
            if horiz and y == v[1] and min(v[0], v[2]) < x < max(v[0], v[2]):
                raise RuntimeError("桥接线穿过元件 @(%d,%d): %s" % (x, y, t))


def t8err(path):
    r = subprocess.run(
        ['java', '-Xmx700m', '-Xms64m', '-XX:+UseSerialGC',
         '-cp', '.;../cs3410.jar', 'T8Err', path, '流水线中断', '100'],
        cwd=LX, capture_output=True, timeout=180)
    m = re.search(r'ERROR\([^)]*\)=\s*(\d+)', r.stdout.decode('gbk', errors='replace'))
    return int(m.group(1)) if m else 999


def main():
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    circ = args[0]
    if '--list' in args:
        print("已实测 ERROR=0 的安全落点：")
        for p in SAFE:
            print("  ", p)
        return
    try:
        nx, ny = int(args[1]), int(args[2])
    except (IndexError, ValueError):
        raise SystemExit("用法: move_tunnel_safe.py <circ> <new_x> <new_y> [--apply]")
    new = (nx, ny)
    do_apply = '--apply' in args
    if new not in SAFE:
        print("⚠ (%d,%d) 不在已实测安全落点内；仍会先 dry-run 校验，若不通过会拒绝落盘。" % new)

    raw = open(circ, 'rb').read()
    s = raw.decode('utf-8')
    a, b = split_circuit(s)
    seg = s[a:b]
    st, en, blk, old = find_tunnel(seg)
    print("当前 R1FOWARD @ %s -> 目标 %s" % (old, new))

    deletions, additions = bridge_wires(old, new)
    t = seg
    for d in deletions:
        t = t.replace(d, '', 1)
    newblk = re.sub(r'loc="\(-?\d+,-?\d+\)"',
                    'loc="(%d,%d)"' % new, blk, count=1)
    t = t[:st] + newblk + t[en:]
    t = t.replace('</circuit>', '    ' + '\r\n    '.join(additions) + '\r\n  </circuit>', 1)
    validate_geometry(additions, seg, vacated=[old])

    out = (s[:a] + t + s[b:]).encode('utf-8')
    assert out.count(b'\n') - out.count(b'\r\n') == 0, "纯 CRLF 校验失败"
    print("桥接线: 删 %s" % deletions)
    print("        增 %s" % additions)

    # 临时文件跑 T8Err
    tmp = os.path.join(os.path.dirname(circ), '_move_probe.circ')
    open(tmp, 'wb').write(out)
    try:
        e = t8err(tmp)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    print("T8Err 流水线中断 ERROR =", e)
    if e != 0:
        print("*** 校验未通过，拒绝写入（原文件未动）")
        sys.exit(2)

    print("几何 + 功能校验通过 | bytes %d | md5 %s" % (len(out), hashlib.md5(out).hexdigest()))
    if do_apply:
        bak = circ + '.bak_before_move'
        shutil.copyfile(circ, bak)
        open(circ, 'wb').write(out)
        print("WROTE", circ, "| 备份", bak)
    else:
        print("DRY RUN ONLY — 加 --apply 才落盘")


if __name__ == '__main__':
    main()
