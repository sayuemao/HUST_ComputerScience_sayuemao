# -*- coding: utf-8 -*-
"""真实 Logisim GUI 验证：打开调试副本 → 点「仿真/时钟连续」→ 轮询画面 → 截图存证。

用法: python gui_run.py <circ绝对路径> <输出目录> <标签>
退出后打印最终截图路径。
"""
import os, sys, time, subprocess, hashlib

import numpy as np
from PIL import Image
import pyautogui
import pygetwindow as gw

pyautogui.FAILSAFE = False
BASE = r"C:\Users\rui\Desktop\暂时使用\硬件综合训练"
LOGISIM = os.path.join(BASE, r"3_调试_可删\gui_env\logisim-ita-cn-20200118.exe")
MENU_SIM = (175, 51)
MENU_TICKS = (299, 309)


def launch(circ):
    p = subprocess.Popen([LOGISIM, circ])
    tag = os.path.basename(circ).replace(".circ", "")
    for i in range(120):
        ws = [w for w in gw.getAllWindows() if tag in (w.title or "")]
        if ws:
            return p, ws[0]
        time.sleep(1)
    return p, None


def act(w):
    for _ in range(8):
        try:
            w.activate()
            return True
        except Exception:
            time.sleep(0.4)
    return False


def rect(w):
    return (w.left, w.top, w.width, w.height)


def sig(im):
    return hashlib.md5(np.array(im.convert("L").resize((160, 60))).tobytes()).hexdigest()


def main():
    circ, outdir, label = sys.argv[1], sys.argv[2], sys.argv[3]
    dur = int(sys.argv[4]) if len(sys.argv) > 4 else 240
    os.makedirs(outdir, exist_ok=True)
    print("电路:", circ, flush=True)
    proc, win = launch(circ)
    if win is None:
        print("!! 窗口没出现；进程 rc=", proc.poll(), flush=True)
        sys.exit(1)
    print("窗口:", win.title, rect(win), flush=True)
    act(win)
    time.sleep(2)
    # 点标题栏取焦点（不点画布，避免误触按钮）
    pyautogui.click(win.left + win.width // 2, win.top + 12)
    time.sleep(1.5)
    im0 = pyautogui.screenshot(region=rect(win))
    im0.save(os.path.join(outdir, "%s_00_loaded.png" % label))
    print("已存 00_loaded", flush=True)

    pyautogui.click(win.left + MENU_SIM[0], win.top + MENU_SIM[1])
    time.sleep(1.2)
    pyautogui.screenshot(region=rect(win)).save(os.path.join(outdir, "%s_01_menu.png" % label))
    pyautogui.click(win.left + MENU_TICKS[0], win.top + MENU_TICKS[1])
    time.sleep(1.5)
    print("已点 时钟连续", flush=True)

    prev, stable, t = None, 0, 0
    while t < dur:
        time.sleep(4)
        t += 4
        im = pyautogui.screenshot(region=rect(win))
        s = sig(im)
        if prev is not None and s == prev:
            stable += 1
        else:
            stable = 0
        prev = s
        if t % 20 == 0:
            print("  t=%ds stable=%d" % (t, stable), flush=True)
        if stable >= 3 and t > 12:
            print("t=%ds 画面稳定 -> 判停机" % t, flush=True)
            break
    pyautogui.screenshot(region=rect(win)).save(os.path.join(outdir, "%s_02_final.png" % label))
    print("已存 02_final", flush=True)
    proc.terminate()
    time.sleep(1)
    print("DONE", flush=True)


main()
