# -*- coding: utf-8 -*-
"""beauty_geometry.py — 三子电路「坐标级」美化（隧道拉开 / 模块整块平移 / 死件扫描）

与 beauty_apply.py 的分工：
  beauty_apply.py  = 纯显示层（Text loc/font/halign、Tunnel facing/labelfont）
  beauty_geometry.py = 坐标层（Tunnel loc、wire 端点、整块平移）

核心安全前提（已由只读调研验证）：
  * Logisim 同名 Tunnel 靠 label 连网，与坐标无关 => 无 wire 的隧道改 loc 电气零影响。
  * 下半部散落模块无跨界 wire，对外只靠同名 Tunnel 广播 =>
    把模块内所有 comp loc 与所有 wire 端点加同一 (dx,dy)，内部相对几何不变，电气不变。
  * wire 只能水平/垂直；dx,dy 恒为 10 的倍数；绝不产生斜线/零长线。

用法：
  python beauty_geometry.py tunnels             # dry-run：隧道坐标拉开
  python beauty_geometry.py tunnels --apply
  python beauty_geometry.py dead                # 死件扫描报告（只读）
  python beauty_geometry.py layout              # dry-run：模块整块平移
  python beauty_geometry.py layout --apply
"""
import os
import re
import sys
import shutil
import hashlib
from collections import defaultdict

BASE = "<WORKSPACE>"
CIRC = BASE + "/1_电路_在用/cpu21_riscv_final_美化_三子电路_工作中.circ"
BAKDIR = BASE + "/3_调试_可删"
NAMES = {"A": "◇单周期+多级中断", "B": "◇流水线中断", "C": "◇动态预测流水线"}

# ---------------------------------------------------------------- 隧道拉开方案
# 依据只读调研 §4.3（仅改 loc，14/14 簇可解、全局 0 残留）+ 2 个 W 簇改沿 x 错开
# ('t', old_xy, new_xy)                 隧道 loc 改动（label/facing/width 一律不动）
# ('w', (x1,y1,x2,y2), (x1,y1,x2,y2))  水平 wire 端点延长（只允许改 to 的 x）
TUNNEL_PLAN = {
    "A": [
        ("t", (2330, 960), (2360, 960)),                       # W2 沿 x 错开，W1/W3 同列差 20
        ("w", (2300, 960, 2330, 960), (2300, 960, 2360, 960)),
        ("t", (3580, 1100), (3550, 1100)),                     # DEPTH 沿 x 错开（行簇 dx=10 -> 40）
    ],
    "B": [
        ("t", (2820, 2430), (2820, 2450)),
        ("t", (20, 1852), (50, 1852)),                         # IR 三连：中间那个沿 x 离开同列
        ("t", (20, 1912), (50, 1912)),                         # clr 三连
        ("t", (20, 2130), (20, 2150)),
        ("t", (2420, 2430), (2420, 2450)),
        ("t", (720, 270), (720, 290)),                         # 上半部垂直短线，下方隧道沿 y 拉开
        ("w", (720, 260, 720, 270), (720, 260, 720, 290)),
        ("t", (1250, 2170), (1280, 2170)),                     # EPC 三连
        ("t", (300, 270), (300, 290)),
        ("w", (300, 260, 300, 270), (300, 260, 300, 290)),
        ("t", (150, 1912), (180, 1912)),                       # W 三连：中间那个沿 x 错开
        ("w", (140, 1912, 150, 1912), (140, 1912, 180, 1912)),
        ("t", (3220, 2440), (3250, 2440)),                     # NO 三连
        ("t", (2020, 2130), (2020, 2150)),
    ],
    # 注意：(1620,2420/2430/2440) 的 EX.PC / 分支预测地址 / IF.PC 三连**不得移动**。
    # 8 个候选落点 + 5 组同簇替代方案经 DumpNets dynamic 实测：只有全部保持原位才 halted@3521，
    # 移动任一个都会 -1 跑飞或变成 4593 —— 它们靠锚点贴合 D5 模块元件引脚（无 wire 的隐式端口）。
    # 该簇改用 facing 差异化 + 9 号字消除视觉压字，坐标保留，C 允许残留 2 对 <20px。
    "C": [
        ("t", (720, 270), (720, 290)),
        ("w", (720, 260, 720, 270), (720, 260, 720, 290)),
        ("t", (300, 270), (300, 290)),
        ("w", (300, 260, 300, 270), (300, 260, 300, 290)),
    ],
}

# ---------------------------------------------------------------- 模块平移方案
# 依据只读调研 §6：目标格全部为严格空白格，同行顶边 y 一致、列间距 400。
# ('m', 名称, 原bbox(x0,y0,x1,y1), (dx,dy), 目标格)
LAYOUT_PLAN = {
    "A": [
        ("m", "S1", (1630, 1290, 1750, 1310), (-10, 830), "r07c04"),
        ("m", "S2", (1630, 1550, 1750, 1570), (390, 570), "r07c05"),
        ("m", "S3", (1630, 1810, 1750, 1830), (790, 310), "r07c06"),
    ],
    "C": [
        ("m", "D1", (330, 1860, 330, 1860), (-310, 560), "r08c00"),
        ("m", "D2", (610, 1860, 610, 1860), (-190, 560), "r08c01"),
        ("m", "D3", (830, 1860, 910, 1910), (-10, 560), "r08c02"),
        ("m", "D4", (1010, 1860, 1110, 1910), (210, 560), "r08c03"),
        ("m", "D5", (390, 2000, 440, 2050), (1230, 420), "r08c04"),
        ("m", "D6", (1160, 2030, 1215, 2060), (-1140, 690), "r09c00"),
        ("m", "D7", (580, 2062, 710, 2160), (-160, 658), "r09c01"),
        ("m", "D8", (870, 2130, 910, 2160), (-50, 590), "r09c02"),
        ("m", "D9", (1070, 2130, 1110, 2160), (150, 590), "r09c03"),
    ],
    "B": [
        ("m", "P1", (280, 2448, 410, 2560), (-260, -628), "r06c00"),
        ("m", "P2", (1470, 2480, 1510, 2510), (-1050, -660), "r06c01"),
        ("m", "P3", (1670, 2480, 1710, 2510), (-850, -660), "r06c02"),
        ("m", "P4", (1870, 2490, 1910, 2510), (-650, -670), "r06c03"),
        ("m", "P5", (2020, 2490, 2060, 2510), (-400, -670), "r06c04"),
        ("m", "P6", (830, 2652, 910, 2710), (1190, -832), "r06c05"),
        ("m", "P7", (1440, 2652, 1440, 2652), (980, -832), "r06c06"),
        ("m", "P8", (1560, 2690, 1710, 2830), (1260, -870), "r06c07"),
        ("m", "P9", (180, 2880, 180, 2880), (3040, -1060), "r06c08"),
        ("m", "P10", (580, 2930, 730, 2950), (3040, -1110), "r06c09"),
        ("m", "P11", (230, 2940, 270, 2960), (-210, -820), "r07c00"),
        ("m", "P12", (410, 2940, 450, 2960), (10, -820), "r07c01"),
        ("m", "P13", (1160, 2950, 1310, 3010), (-340, -830), "r07c02"),
        ("m", "P14", (830, 2990, 910, 3050), (390, -870), "r07c03"),
        ("m", "P15", (580, 3030, 730, 3050), (1040, -910), "r07c04"),
        ("m", "P16", (230, 3040, 270, 3060), (1790, -920), "r07c05"),
        ("m", "P17", (410, 3040, 450, 3060), (2010, -920), "r07c06"),
        ("m", "P18", (1260, 3040, 1810, 3110), (1560, -920), "r07c07"),
        ("m", "P19", (580, 3130, 730, 3150), (3040, -1010), "r07c09"),
        ("m", "P20", (230, 3140, 270, 3160), (2190, -720), "r08c06"),
        ("m", "P21", (410, 3140, 450, 3160), (2410, -720), "r08c07"),
        ("m", "P22", (860, 3220, 910, 3250), (2360, -800), "r08c08"),
        ("m", "P23", (600, 3258, 600, 3258), (3020, -838), "r08c09"),
        ("m", "P24", (670, 3300, 710, 3320), (1350, -580), "r09c05"),
        ("m", "P25", (1170, 3370, 1210, 3400), (1250, -650), "r09c06"),
        ("m", "P26", (860, 3390, 910, 3410), (1960, -670), "r09c07"),
        ("m", "P27", (1020, 3425, 1060, 3455), (2200, -705), "r09c08"),
        ("m", "P28", (860, 3480, 1010, 3540), (2760, -760), "r09c09"),
        ("m", "P29", (820, 3558, 820, 3558), (1200, -538), "r10c05"),
    ],
}


# ---------------------------------------------------------------- 通用解析
def split_circuits(s):
    ms = list(re.finditer(r'<circuit name="([^"]+)"', s))
    out = []
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(s)
        out.append((m.group(1), m.start(), end))
    return out


def comps_of(seg):
    """返回 [(start,end,x,y,name,attrs_dict,raw)]"""
    out = []
    for m in re.finditer(r'<comp[^>]*loc="\((-?\d+),(-?\d+)\)"[^>]*>[\s\S]*?</comp>', seg):
        raw = m.group(0)
        head = raw.split('>')[0]
        nm = re.search(r'name="([^"]+)"', head)
        attrs = dict(re.findall(r'<a name="([^"]+)" val="([^"]*)"', raw))
        out.append(dict(start=m.start(), end=m.end(), x=int(m.group(1)), y=int(m.group(2)),
                        name=nm.group(1) if nm else '', attrs=attrs, raw=raw))
    return out


def wires_of(seg):
    """返回 [(start,end,x1,y1,x2,y2,raw)]"""
    out = []
    for m in re.finditer(r'<wire from="\((-?\d+),(-?\d+)\)" to="\((-?\d+),(-?\d+)\)"[^>]*/>', seg):
        out.append(dict(start=m.start(), end=m.end(), x1=int(m.group(1)), y1=int(m.group(2)),
                        x2=int(m.group(3)), y2=int(m.group(4)), raw=m.group(0)))
    return out


def point_on_wire(px, py, w):
    x1, y1, x2, y2 = w['x1'], w['y1'], w['x2'], w['y2']
    if x1 == x2 == px:
        return min(y1, y2) <= py <= max(y1, y2)
    if y1 == y2 == py:
        return min(x1, x2) <= px <= max(x1, x2)
    return False


def seg_intersects_rect(w, x0, y0, x1, y1):
    """导线线段（水平/垂直）是否与闭矩形相交"""
    a, b, c, d = w['x1'], w['y1'], w['x2'], w['y2']
    if a == c:  # vertical
        return x0 <= a <= x1 and not (max(b, d) < y0 or min(b, d) > y1)
    if b == d:  # horizontal
        return y0 <= b <= y1 and not (max(a, c) < x0 or min(a, c) > x1)
    return True  # 斜线一律视为冲突


def check_target(seg, px, py, label):
    """目标点必须：无 comp、无 wire 端点、不落在任何 wire 内部"""
    for c in comps_of(seg):
        if c['x'] == px and c['y'] == py:
            return "%s (%d,%d) 已有元件 %s" % (label, px, py, c['name'])
    for w in wires_of(seg):
        if (w['x1'] == px and w['y1'] == py) or (w['x2'] == px and w['y2'] == py):
            return "%s (%d,%d) 已是 wire 端点" % (label, px, py)
        if point_on_wire(px, py, w):
            return "%s (%d,%d) 落在 wire 内部" % (label, px, py)
    return None


def check_wire_path(seg, w_new, label, skip=None):
    """新/改动的导线路径上不得有其它元件（端点、即将腾空的位置除外）"""
    skip = skip or set()
    a, b, c, d = w_new
    for cp in comps_of(seg):
        x, y = cp['x'], cp['y']
        if (x, y) in ((a, b), (c, d)) or (x, y) in skip:
            continue
        if a == c and x == a and min(b, d) < y < max(b, d):
            return "%s 路径穿过元件 %s@(%d,%d)" % (label, cp['name'], x, y)
        if b == d and y == b and min(a, c) < x < max(a, c):
            return "%s 路径穿过元件 %s@(%d,%d)" % (label, cp['name'], x, y)
    return None


def replace_in_seg(seg, edits):
    """edits = [(start,end,newtext)]，从后往前替换"""
    for st, en, txt in sorted(edits, key=lambda e: -e[0]):
        seg = seg[:st] + txt + seg[en:]
    return seg


def final_checks(s, orig, allowed, tag):
    assert s.count('\n') - s.count('\r\n') == 0, "裸 LF"
    a, b = split_circuits(orig), split_circuits(s)
    assert [x[0] for x in a] == [x[0] for x in b] and len(a) == 25, "电路集合变化"
    changed = [a[i][0] for i in range(len(a)) if orig[a[i][1]:a[i][2]] != s[b[i][1]:b[i][2]]]
    assert set(changed) <= allowed, "越界修改: %s" % changed
    ws = re.findall(r'<wire from="\((-?\d+),(-?\d+)\)" to="\((-?\d+),(-?\d+)\)"', s)
    diag = sum(1 for x1, y1, x2, y2 in ws if x1 != x2 and y1 != y2)
    zero = sum(1 for x1, y1, x2, y2 in ws if x1 == x2 and y1 == y2)
    assert diag == 0 and zero == 0, "斜线 %d / 零长 %d" % (diag, zero)
    print("  [%s] changed circuits=%s | wires=%d diag=0 zero=0 | CRLF ok" % (tag, changed, len(ws)))
    return changed


# ---------------------------------------------------------------- 命令 1：隧道拉开
def do_tunnels(s, verbose=True):
    print("=== TUNNEL LAYOUT ===")
    for ck, items in TUNNEL_PLAN.items():
        target = NAMES[ck]
        bounds = split_circuits(s)
        hit = [x for x in bounds if x[0] == target]
        assert len(hit) == 1
        a0, b0 = hit[0][1], hit[0][2]
        seg = s[a0:b0]
        cs, ws = comps_of(seg), wires_of(seg)
        # 先把计划里所有旧坐标视为"将腾空"
        vacated = {(x, y) for k, o, n in items if k == 't' for x, y in [o]}
        edits = []
        for item in items:
            if item[0] == 't':
                old, new = item[1], item[2]
                found = [c for c in cs if (c['x'], c['y']) == old and c['name'] == 'Tunnel']
                assert len(found) == 1, "%s Tunnel @%s 未唯一命中" % (ck, old)
                c = found[0]
                # 冲突检查（排除将腾空的位置）
                err = None
                for cp in cs:
                    if (cp['x'], cp['y']) == new and (cp['x'], cp['y']) not in vacated:
                        err = "%s %s 目标已有元件 %s" % (ck, old, cp['name'])
                if not err:
                    for w in ws:
                        if point_on_wire(new[0], new[1], w):
                            err = "%s %s 目标落在 wire 内部" % (ck, old)
                assert not err, err
                nb = re.sub(r'loc="\(-?\d+,-?\d+\)"', 'loc="(%d,%d)"' % new, c['raw'], count=1)
                edits.append((c['start'], c['end'], nb))
                if verbose:
                    print("  %s  %-16s %s -> %s" % (ck, c['attrs'].get('label', '?'), old, new))
            else:
                old, new = item[1], item[2]
                found = [w for w in ws if (w['x1'], w['y1'], w['x2'], w['y2']) == old]
                assert len(found) == 1, "%s wire %s 未命中" % (ck, old)
                w = found[0]
                horiz = (old[1] == old[3] and new[1] == new[3])
                vert = (old[0] == old[2] and new[0] == new[2])
                assert horiz or vert, "只允许水平/垂直线沿自身方向延长"
                err = check_wire_path(seg, new, "%s wire" % ck, skip=vacated)
                assert not err, err
                nb = w['raw'].replace('to="(%d,%d)"' % (old[2], old[3]),
                                      'to="(%d,%d)"' % (new[2], new[3]), 1)
                assert nb != w['raw']
                edits.append((w['start'], w['end'], nb))
                if verbose:
                    print("  %s  wire %s -> %s" % (ck, old, new))
        seg = replace_in_seg(seg, edits)
        s = s[:a0] + seg + s[b0:]
        # 复核该电路：扎堆对数量
        seg2 = [x for x in split_circuits(s) if x[0] == target][0]
        seg2 = s[seg2[1]:seg2[2]]
        ts = sorted((c['x'], c['y']) for c in comps_of(seg2) if c['name'] == 'Tunnel')
        byx = defaultdict(list)
        byy = defaultdict(list)
        for x, y in ts:
            byx[x].append(y)
            byy[y].append(x)
        pile = 0
        for arr in list(byx.values()) + list(byy.values()):
            arr.sort()
            pile += sum(1 for i in range(len(arr) - 1) if arr[i + 1] - arr[i] < 20)
        expect = 2 if ck == "C" else 0       # C 的 D5 三连因隐式端口贴合而保留
        print("  %s 剩余 <20px 扎堆对 = %d (允许 %d)" % (ck, pile, expect))
        assert pile == expect, "%s 扎堆对 %d != %d" % (ck, pile, expect)
    return s


# ---------------------------------------------------------------- 命令 2：死件扫描
def do_dead(s):
    print("=== DEAD COMPONENT SCAN ===")
    total_cand = 0
    for ck, nm in NAMES.items():
        hit = [x for x in split_circuits(s) if x[0] == nm]
        seg = s[hit[0][1]:hit[0][2]]
        cs, ws = comps_of(seg), wires_of(seg)
        touched = set()
        for w in ws:
            touched.add((w['x1'], w['y1']))
            touched.add((w['x2'], w['y2']))
        for w in ws:
            for c in cs:
                if point_on_wire(c['x'], c['y'], w):
                    touched.add((c['x'], c['y']))
        cand = [c for c in cs if c['name'] not in ('Tunnel', 'Text')
                and (c['x'], c['y']) not in touched]
        print("  %s %s: 无导线接触的非 Tunnel/Text 元件 = %d" % (ck, nm, len(cand)))
        for c in cand:
            # 隐式端口贴合判定：30px 内有另一个非 Text 元件 => 视为连接，不可删
            near = [(o['name'], o['x'], o['y']) for o in cs
                    if o is not c and o['name'] != 'Text'
                    and abs(o['x'] - c['x']) <= 30 and abs(o['y'] - c['y']) <= 30]
            verdict = "隐式端口贴合 -> 保留" if near else "★ 候选死件（需 NetAt 复核）"
            print("     %-16s (%d,%d)  %s  near=%s" %
                  (c['name'], c['x'], c['y'], verdict, near[:3]))
            if not near:
                total_cand += 1
    print("  结论：需进一步 NetAt 复核的候选 = %d" % total_cand)
    return total_cand


# ---------------------------------------------------------------- 命令 4：死件清理
# 已用 NetAt 逐个复核（2026-11-06）：
#   (3320,1030) net root #1117, net points=1, 网上仅 Constant 自己 -> 真孤立，删除零电气影响。
# 其余 10 个候选经 NetAt / PortsAt 证实为「隐式端口贴合」或「子电路实例多端口」-> 全部保留：
#   Constant(1790,1310) B/C 连 Comparator@(1830,1300) IN
#   Constant(3320,1150) A  连 D Flip-Flop@(3350,1090) IN
#   Comparator(2670,1300) A 输出悬空但输入端接优先级比较网，保留
#   IF/ID(650,1030) / ID/EX(1340,990) / 气泡冲突检测逻辑(500,530) 为子电路实例，端口见 PortsAt
DEAD_VERIFIED = {
    "A": [(3320, 1030, "Constant")],
    "B": [],
    "C": [],
}


def do_deadclean(s, verbose=True):
    print("=== DEAD CLEAN (NetAt-verified) ===")
    for ck, items in DEAD_VERIFIED.items():
        if not items:
            print("  %s 无可删死件" % ck)
            continue
        target = NAMES[ck]
        hit = [x for x in split_circuits(s) if x[0] == target]
        a0, b0 = hit[0][1], hit[0][2]
        seg = s[a0:b0]
        w_before = len(wires_of(seg))
        edits = []
        for x, y, expect in items:
            found = [c for c in comps_of(seg) if (c['x'], c['y']) == (x, y)]
            assert len(found) == 1, "%s 死件 @(%d,%d) 未唯一命中" % (ck, x, y)
            c = found[0]
            assert c['name'] == expect, "%s @(%d,%d) 类型 %s != %s" % (ck, x, y, c['name'], expect)
            # 二次确认：该坐标不能是任何 wire 的端点或内部点
            for w in wires_of(seg):
                assert not point_on_wire(x, y, w), "%s @(%d,%d) 仍在 wire 上" % (ck, x, y)
            tail = "\r\n" if seg[c['end']:c['end'] + 2] == "\r\n" else ""
            edits.append((c['start'], c['end'] + len(tail), ""))
            if verbose:
                print("  %s 删除孤立 %s @(%d,%d)" % (ck, expect, x, y))
        seg = replace_in_seg(seg, edits)
        assert len(wires_of(seg)) == w_before, "删除影响了 wire"
        s = s[:a0] + seg + s[b0:]
    return s


# ---------------------------------------------------------------- 命令 3：整块平移
def module_members(seg, box):
    """取 bbox 内所有 comp 与所有两端都在 bbox 内的 wire（调研已验证无跨界 wire）"""
    x0, y0, x1, y1 = box
    cs = [c for c in comps_of(seg) if x0 <= c['x'] <= x1 and y0 <= c['y'] <= y1]
    ws = [w for w in wires_of(seg)
          if x0 <= w['x1'] <= x1 and y0 <= w['y1'] <= y1
          and x0 <= w['x2'] <= x1 and y0 <= w['y2'] <= y1]
    return cs, ws


def do_layout(s, verbose=True):
    print("=== MODULE LAYOUT (整块平移) ===")
    for ck in ["A", "C", "B"]:
        target = NAMES[ck]
        bounds = split_circuits(s)
        hit = [x for x in bounds if x[0] == target]
        a0, b0 = hit[0][1], hit[0][2]
        seg = s[a0:b0]
        all_cs, all_ws = comps_of(seg), wires_of(seg)
        # 收集每个模块的成员，先校验互不重叠、总数吻合
        moves = []
        seen_c, seen_w = set(), set()
        for item in LAYOUT_PLAN[ck]:
            _, mid, box, (dx, dy), slot = item
            cs, ws = module_members(seg, box)
            assert cs, "%s %s bbox 内无元件" % (ck, mid)
            for c in cs:
                assert c['start'] not in seen_c, "%s %s 与别的模块重叠 comp@(%d,%d)" % (ck, mid, c['x'], c['y'])
                seen_c.add(c['start'])
            for w in ws:
                assert w['start'] not in seen_w, "%s %s 与别的模块重叠 wire" % (ck, mid)
                seen_w.add(w['start'])
            # 目标 bbox 与区域外元件/wire 冲突检查
            nx0, ny0, nx1, ny1 = box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy
            for c in all_cs:
                if c['start'] in seen_c:
                    continue
                if nx0 - 20 <= c['x'] <= nx1 + 20 and ny0 - 20 <= c['y'] <= ny1 + 20:
                    raise RuntimeError("%s %s 目标格与元件 %s@(%d,%d) 冲突" %
                                       (ck, mid, c['name'], c['x'], c['y']))
            for w in all_ws:
                if w['start'] in seen_w:
                    continue
                if seg_intersects_rect(w, nx0 - 20, ny0 - 20, nx1 + 20, ny1 + 20):
                    raise RuntimeError("%s %s 目标格与区域外 wire 冲突" % (ck, mid))
            moves.append((mid, cs, ws, dx, dy, slot))
        edits = []
        for mid, cs, ws, dx, dy, slot in moves:
            # 关键约束是导线方向，不是位移本身是否 10 的倍数：
            # 调研方案让「模块左上角」对齐到 (400j+20, 300k+20)，故 dy 可能含 8/5/2 等尾数；
            # 平移是刚性变换，水平/垂直与长度均保持。
            for w in ws:
                nx1, ny1, nx2, ny2 = w['x1'] + dx, w['y1'] + dy, w['x2'] + dx, w['y2'] + dy
                assert (nx1 == nx2) != (ny1 == ny2), "%s %s 平移产生斜线" % (ck, mid)
                assert (nx1, ny1) != (nx2, ny2), "%s %s 平移产生零长线" % (ck, mid)
            for c in cs:
                nb = re.sub(r'loc="\(-?\d+,-?\d+\)"',
                            'loc="(%d,%d)"' % (c['x'] + dx, c['y'] + dy), c['raw'], count=1)
                edits.append((c['start'], c['end'], nb))
            for w in ws:
                nb = w['raw']
                nb = nb.replace('from="(%d,%d)"' % (w['x1'], w['y1']),
                                'from="(%d,%d)"' % (w['x1'] + dx, w['y1'] + dy), 1)
                nb = nb.replace('to="(%d,%d)"' % (w['x2'], w['y2']),
                                'to="(%d,%d)"' % (w['x2'] + dx, w['y2'] + dy), 1)
                assert nb != w['raw']
                edits.append((w['start'], w['end'], nb))
            if verbose:
                print("  %s %-4s %2d comp / %2d wire  (%+d,%+d) -> %s" %
                      (ck, mid, len(cs), len(ws), dx, dy, slot))
        seg = replace_in_seg(seg, edits)
        s = s[:a0] + seg + s[b0:]
        print("  %s 共平移 %d 个模块 / %d comp / %d wire" %
              (ck, len(moves), len(seen_c), len(seen_w)))
    return s


# ---------------------------------------------------------------- main
def main():
    cmd = sys.argv[1]
    do_apply = "--apply" in sys.argv
    raw = open(CIRC, "rb").read()
    before = hashlib.md5(raw).hexdigest()
    orig = raw.decode("utf-8")
    s = orig

    if cmd == "tunnels":
        s = do_tunnels(s)
        changed = final_checks(s, orig, set(NAMES.values()), "tunnels")
    elif cmd == "layout":
        s = do_layout(s)
        changed = final_checks(s, orig, set(NAMES.values()), "layout")
    elif cmd == "deadclean":
        s = do_deadclean(s)
        changed = final_checks(s, orig, set(NAMES.values()), "deadclean")
    elif cmd == "dead":
        do_dead(s)
        return
    else:
        raise SystemExit(__doc__)

    print("  chars %d -> %d" % (len(orig), len(s)))
    if do_apply:
        bak = BAKDIR + "/_bak_几何_%s_前.circ" % cmd
        shutil.copyfile(CIRC, bak)
        out = s.encode("utf-8")
        open(CIRC, "wb").write(out)
        print("WROTE", CIRC, len(out), "bytes  md5", hashlib.md5(out).hexdigest(), "(was", before + ")")
        print("BACKUP", bak)
    else:
        print("DRY RUN ONLY — nothing written")


if __name__ == "__main__":
    main()
