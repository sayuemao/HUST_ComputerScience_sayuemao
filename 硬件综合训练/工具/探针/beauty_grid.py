# -*- coding: utf-8 -*-
"""beauty_grid.py — 三子电路美化：Logisim GUI 真实渲染导出 + 固定方格子切块 + before/after 并排

用法（Python 解释器用 workbuddy 自带那个，依赖 pyautogui / pygetwindow / Pillow）：
  python beauty_grid.py export <A|B|C> <输出png> [调试副本.circ]
  python beauty_grid.py cut <png> <输出目录> <标签> [格宽 格高 放大倍数]
  python beauty_grid.py pair <before.png> <after.png> <输出png> ["(x0,y0,x1,y1)"]

说明：
  * export 用 Logisim 自带的「文件 → 导出图片...」(100% / PNG / 打印视图)，得到整幅电路的
    真实渲染图，不受视口大小、滚动位置和屏幕浮窗影响；坐标与电路坐标近似 1:1。
  * 电路列表用 Home + Down 定位，不依赖列表滚动位置；文件保存框用 Alt+N 助记符聚焦，
    不依赖对话框大小（历史两次硬编码点击都失败）。
  * cut 按固定 400x300 px 方格横排纵列切块，每格单独出 PNG（2x 放大便于识图），
    另出缩略索引拼图 sheet + 每格非白像素占比索引 txt，用来快速定位热点格。
  * pair 只做纯并排 PNG（BEFORE / AFTER），不生成任何红/绿差异标注。
"""
import os
import sys
import time
import glob
import math
import shutil
import subprocess

BASE = "<WORKSPACE>"
EXE = BASE + "/3_调试_可删/gui_env/logisim-ita-cn-20200118.exe"
VIEW = BASE + "/3_调试_可删/gui_env/beauty_view.circ"
GUI_DIR = BASE + "/3_调试_可删/gui"
TMPDIRS = ["~", BASE + "/3_调试_可删/gui_env"]

CIRCUITS = {
    "A": ("◇单周期+多级中断", 13),
    "B": ("◇流水线中断", 14),
    "C": ("◇动态预测流水线", 15),
}


def wait_window(pred, timeout=120):
    import pygetwindow as gw
    for _ in range(timeout):
        time.sleep(1)
        hits = [w for w in gw.getAllWindows() if pred(w) and w.width > 300]
        if hits:
            return hits[0]
    return None


def export(tag, out, view=VIEW):
    import pyautogui
    from PIL import Image

    if tag not in CIRCUITS:
        raise ValueError("tag must be A / B / C")
    cname, idx = CIRCUITS[tag]
    tmpname = "_bg_%s.png" % tag
    for d in TMPDIRS + [GUI_DIR]:
        for f in glob.glob(d + "/_bg_*.png"):
            try:
                os.remove(f)
            except OSError:
                pass

    proc = subprocess.Popen([EXE, view])
    try:
        win = wait_window(lambda w: ("◇" in w.title or "Logisim" in w.title) and w.width > 400)
        if not win:
            raise RuntimeError("Logisim main window not found")
        for _ in range(6):
            try:
                win.activate()
                break
            except Exception:
                time.sleep(1)
        pyautogui.click(win.left + win.width // 2, win.top + 12)
        time.sleep(2)

        pyautogui.click(22, 45)      # 文件
        time.sleep(1)
        pyautogui.click(60, 284)     # 导出图片...
        time.sleep(2)

        dlg = wait_window(lambda w: "导出图片" in w.title, timeout=20)
        if not dlg:
            raise RuntimeError("export dialog not found")
        pyautogui.click(dlg.left + dlg.width * 0.50, dlg.top + dlg.height * 0.30)
        time.sleep(0.4)
        pyautogui.press("home")
        time.sleep(0.2)
        for _ in range(idx - 1):
            pyautogui.press("down")
            time.sleep(0.05)
        time.sleep(0.4)
        pyautogui.screenshot(region=(dlg.left, dlg.top, dlg.width, dlg.height)).save(
            GUI_DIR + "/_dlg_selected_%s.png" % tag)
        print("  selected circuit: %s (list index %d)" % (cname, idx))

        pyautogui.click(dlg.left + dlg.width * 0.71, dlg.top + dlg.height * 0.91)  # OK
        chooser = wait_window(lambda w: "选择导出文件" in w.title, timeout=20)
        if not chooser:
            raise RuntimeError("file chooser not found")
        time.sleep(0.8)
        pyautogui.hotkey("alt", "n")     # File Name 助记符
        time.sleep(0.5)
        pyautogui.hotkey("ctrl", "a")
        time.sleep(0.2)
        pyautogui.write(tmpname, interval=0.008)
        time.sleep(0.4)
        pyautogui.press("enter")
        time.sleep(6)

        found = []
        for d in TMPDIRS + [GUI_DIR]:
            found += glob.glob(d + "/_bg_%s*" % tag)
        if not found:
            raise RuntimeError("export produced no file")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shutil.move(found[0], out)
        im = Image.open(out)
        print("EXPORT OK  %s  %d bytes  %s  %s" % (out, os.path.getsize(out), im.size, im.mode))
        return out
    finally:
        proc.terminate()


def cut(png, outdir, tag, cw=400, ch=300, scale=2):
    from PIL import Image, ImageDraw

    os.makedirs(outdir, exist_ok=True)
    im = Image.open(png).convert("RGB")
    W, H = im.size
    cols, rows = math.ceil(W / cw), math.ceil(H / ch)
    idx = []
    for r in range(rows):
        for c in range(cols):
            box = (c * cw, r * ch, min(W, (c + 1) * cw), min(H, (r + 1) * ch))
            cell = im.crop(box)
            small = cell.resize((100, 75))
            px = list(small.getdata())
            nonwhite = sum(1 for p in px if not (p[0] > 245 and p[1] > 245 and p[2] > 245))
            ratio = nonwhite / len(px)
            p = os.path.join(outdir, "%s_r%02dc%02d.png" % (tag, r, c))
            cell.resize((cell.width * scale, cell.height * scale), Image.LANCZOS).save(p)
            idx.append((r, c, ratio, os.path.basename(p)))

    tw, th = 120, 90
    sheet = Image.new("RGB", (cols * tw, rows * (th + 16)), "white")
    d = ImageDraw.Draw(sheet)
    for r, c, ratio, fn in idx:
        cell = Image.open(os.path.join(outdir, fn)).resize((tw, th), Image.LANCZOS)
        sheet.paste(cell, (c * tw, r * (th + 16)))
        d.text((c * tw + 3, r * (th + 16) + th + 2),
               "r%02dc%02d %d%%" % (r, c, round(ratio * 100)), fill=(60, 60, 60))
    sheet.save(os.path.join(outdir, "%s_sheet.png" % tag))

    with open(os.path.join(outdir, "%s_index.txt" % tag), "w", encoding="utf-8") as f:
        f.write("# %s  source=%s  size=%dx%d  cell=%dx%d  grid=%dx%d\n" %
                (tag, os.path.basename(png), W, H, cw, ch, cols, rows))
        for r, c, ratio, fn in idx:
            f.write("r%02dc%02d  nonwhite=%5.1f%%  %s\n" % (r, c, ratio * 100, fn))
    busy = sum(1 for x in idx if x[2] > 0.02)
    print("CUT %s  grid %dx%d = %d cells | non-empty(>2%%): %d | sheet: %s_sheet.png" %
          (tag, cols, rows, len(idx), busy, tag))


def pair(before, after, out, box=None):
    from PIL import Image, ImageDraw

    a = Image.open(before).convert("RGB")
    b = Image.open(after).convert("RGB")
    if box:
        a, b = a.crop(box), b.crop(box)
    if a.size != b.size:
        b = b.resize(a.size)
    W, H = a.size
    cv = Image.new("RGB", (W * 2 + 12, H + 26), "white")
    cv.paste(a, (0, 26))
    cv.paste(b, (W + 12, 26))
    d = ImageDraw.Draw(cv)
    d.text((4, 6), "BEFORE", fill=(40, 40, 40))
    d.text((W + 16, 6), "AFTER", fill=(40, 40, 40))
    d.line([(W + 6, 0), (W + 6, H + 26)], fill=(200, 200, 200), width=1)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cv.save(out)
    print("PAIR OK  %s  %s" % (out, cv.size))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "export":
        export(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else VIEW)
    elif cmd == "cut":
        cw = int(sys.argv[5]) if len(sys.argv) > 5 else 400
        ch = int(sys.argv[6]) if len(sys.argv) > 6 else 300
        sc = int(sys.argv[7]) if len(sys.argv) > 7 else 2
        cut(sys.argv[2], sys.argv[3], sys.argv[4], cw, ch, sc)
    elif cmd == "pair":
        box = eval(sys.argv[5]) if len(sys.argv) > 5 else None
        pair(sys.argv[2], sys.argv[3], sys.argv[4], box)
    else:
        raise SystemExit(__doc__)
