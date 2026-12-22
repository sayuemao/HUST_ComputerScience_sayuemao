# -*- coding: utf-8 -*-
"""真机 GUI 验证：气泡流水线跑 risc-v-benchmark_ccab，跑到真停机后读 数码管 + 总周期数。

流程（必须一个脚本跑完——子进程会随命令结束被杀）：
  启动 Logisim（调试副本，main=◇气泡流水线，ROM 已装 219 字 benchmark，数码管下方加了周期数 Probe）
  → 点标题栏取得焦点 → 点「仿真」菜单 → 点「时钟连续」
  → 每 5s 抓一次数码管区域，先确认画面在变（tick 真的在跑），
     再等它从静止（00000000）跳到最终值并连续 4 次不变 → 判定停机
  → 存整窗截图 + 数码管/周期数特写

Logisim 菜单坐标（窗口相对，实测有效）：仿真菜单 (175,51)，时钟连续 (299,309)
"""
import os, sys, time, subprocess, hashlib

import numpy as np
from PIL import Image
import pyautogui
import pygetwindow as gw

BASE = os.path.dirname(os.path.abspath(__file__))
CIRC = os.path.normpath(os.path.join(BASE, r"..\..\3_调试_可删\气泡流水线_GUI验证.circ"))
LOGISIM = os.path.normpath(os.path.join(BASE, r"..\..\工具\logisim-ita-cn-20200118.exe"))
OUT = os.path.normpath(os.path.join(BASE))          # 截图存 _extract
pyautogui.FAILSAFE = False

MENU_SIM = (175, 51)
MENU_TICKS = (299, 309)


def launch():
    p = subprocess.Popen([LOGISIM, CIRC])
    print("已启动 PID=%s" % p.pid, flush=True)
    for i in range(240):
        ws = gw.getWindowsWithTitle("GUI验证")
        if ws:
            return ws[0]
        if i % 15 == 14:
            titles = [w.title for w in gw.getAllWindows() if w.title.strip()]
            print("  [%ds] 还没窗口，当前窗口表: %s" % (i + 1, titles[:12]), flush=True)
            print("       logisim 进程还在? rc=%s" % (p.poll(),), flush=True)
        time.sleep(1)
    return None


def safe_act(w):
    for _ in range(8):
        try:
            w.activate()
            return True
        except Exception:
            time.sleep(0.5)
    return False


def rect(w):
    return (w.left, w.top, w.width, w.height)


def shot(region=None, tag=None):
    im = pyautogui.screenshot(region=region)
    if tag:
        im.save(os.path.join(OUT, tag))
    return im


def red_band(im):
    """找数码管那条亮红色横带，返回 (y0,y1,x0,x1,width) 或 None。"""
    a = np.array(im.convert("RGB"))
    R, G, B = a[:, :, 0].astype(int), a[:, :, 1].astype(int), a[:, :, 2].astype(int)
    mask = (R > 215) & (G < 110) & (B < 110)
    if mask.sum() < 30:
        return None
    rr = mask.sum(axis=1) > 5
    y = 0
    H = mask.shape[0]
    raw = []
    while y < H:
        if rr[y]:
            y0 = y
            while y < H and rr[y]:
                y += 1
            raw.append([y0, y])
        else:
            y += 1
    merged = []
    for r in raw:
        if merged and r[0] - merged[-1][1] < 18:
            merged[-1][1] = r[1]
        else:
            merged.append(list(r))
    best = None
    for (y0, y1) in merged:
        cs = mask[y0:y1, :].sum(axis=0)
        xs = np.where(cs > 3)[0]
        if len(xs) == 0:
            continue
        w = int(xs.max()) - int(xs.min())
        if best is None or w > best[4]:
            best = (y0, y1, int(xs.min()), int(xs.max()), w)
    return best


def sig(im):
    return hashlib.md5(np.array(im.convert("L").resize((160, 60))).tobytes()).hexdigest()


print("=" * 60)
print("气泡流水线 GUI 验证")
print("电路:", CIRC)
print("=" * 60, flush=True)

win = launch()
if win is None:
    print("!! 窗口没出现")
    sys.exit(1)
print("窗口:", win.title, " rect:", rect(win), flush=True)
safe_act(win)
time.sleep(2.0)

# 取焦点（点标题栏，绝不去点电路画布，避免误按 1/2/3/总复位 按钮）
pyautogui.click(win.left + 650, win.top + 12)
time.sleep(1.5)
first = shot(rect(win), "b00_loaded.png")
print("已存 b00_loaded.png（加载后首屏，可查有无报错弹窗）", flush=True)

band0 = red_band(first)
print("数码管横带(默认缩放):", band0, flush=True)

# 打开 仿真 菜单（截图存档，方便出错复盘），再点 时钟连续
pyautogui.click(win.left + MENU_SIM[0], win.top + MENU_SIM[1])
time.sleep(1.5)
shot(rect(win), "b01_menu.png")
pyautogui.click(win.left + MENU_TICKS[0], win.top + MENU_TICKS[1])
time.sleep(1.5)
print("已点 时钟连续", flush=True)

# 轮询区域：围绕数码管横带
if band0:
    y0 = max(0, band0[0] - 30)
    h = min(win.height - y0, 500)
    x0 = max(0, band0[2] - 60)
    wd = min(win.width - x0, 800)
else:
    x0, y0, wd, h = 0, 100, min(win.width, 1300), 400
POLL = (win.left + x0, win.top + y0, wd, h)
print("轮询区域:", POLL, flush=True)

base = None
ticking = False
t = 0
step = 5
deadline = 300
prev_s = None
stable_polls = 0
led_plateau = None
led_changed_at = None
while t < deadline:
    time.sleep(step)
    t += step
    im = shot(POLL)
    s = sig(im)

    # 1) 先在静止画面里确认 tick 真的跑起来
    if not ticking:
        base = base if base is not None else s
        if s != base:
            ticking = True
            print("t=%ds 画面在变 -> tick 已运行 ✓" % t, flush=True)
            prev_s = s
        elif t >= 30:
            print("t=%ds 画面 30s 没变，补发 Ctrl+K 再等" % t, flush=True)
            pyautogui.hotkey("ctrl", "k")
            base = None
            t = 20
        else:
            print("t=%ds 静止（等待 tick）" % t, flush=True)
        continue

    # 2) 数码管内容变化（打印那一刻）
    b = red_band(im)
    if b:
        if led_plateau is None:
            led_plateau = b[4]
        elif abs(b[4] - led_plateau) > 10:
            led_changed_at = t
            print("t=%ds 数码管亮段 %d -> %d（打印发生）" % (t, led_plateau, b[4]), flush=True)

    # 3) 整幅画布停止变化 = Logisim 全局冻结 = 停机
    if prev_s is not None and s == prev_s:
        stable_polls += 1
    else:
        stable_polls = 0
    prev_s = s
    if stable_polls >= 3:
        print("t=%ds === 画面连续 %d 次不变，判定停机 ===\n" % (t, stable_polls), flush=True)
        break
    print("t=%ds 运行中 (数码管变化%s, 静止计数%d)" % (t, "有" if led_changed_at else "无", stable_polls), flush=True)

print("最终截图…", flush=True)
fin = shot(rect(win), "b_final_window.png")
b = red_band(fin)
print("最终横带:", b, flush=True)

if b:
    by0, by1, bx0, bx1, bw = b
    # 数码管特写
    c1 = fin.crop((max(0, bx0 - 40), max(0, by0 - 25), min(fin.width, bx1 + 40), min(fin.height, by1 + 25)))
    c1.resize((c1.width * 3, c1.height * 3), Image.LANCZOS).save(os.path.join(OUT, "b_led.png"))
    # 数码管 + 下方周期数 Probe
    c2 = fin.crop((max(0, bx0 - 80), max(0, by0 - 25), min(fin.width, bx1 + 220), min(fin.height, by1 + 230)))
    c2.resize((c2.width * 3, c2.height * 3), Image.LANCZOS).save(os.path.join(OUT, "b_led_cyc.png"))
    print("已存 b_led.png / b_led_cyc.png", c1.size, c2.size, flush=True)

# 再放大一档，把周期数 Probe 的字放大（放在数码管中点按 ctrl+=）
if b:
    mx = win.left + (b[2] + b[3]) // 2
    my = win.top + (b[0] + b[1]) // 2
    pyautogui.moveTo(mx, my)
    for _ in range(3):
        pyautogui.hotkey("ctrl", "=")
        time.sleep(0.6)
    time.sleep(1.5)
    z = shot(rect(win), "b_zoom_window.png")
    bz = red_band(z)
    print("放大后横带:", bz, flush=True)
    if bz:
        by0, by1, bx0, bx1, bw = bz
        c3 = z.crop((max(0, bx0 - 100), max(0, by0 - 40), min(z.width, bx1 + 300), min(z.height, by1 + 420)))
        c3.resize((c3.width * 2, c3.height * 2), Image.LANCZOS).save(os.path.join(OUT, "b_zoom_led_cyc.png"))
        print("已存 b_zoom_led_cyc.png", c3.size, flush=True)

print("done", flush=True)
