#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
super_pi.py —— CPU 密集型基准程序：用 Machin 公式算 pi 的指定位数。
用法:
    python3 super_pi.py [位数]            默认 5000 位，算一次就退出
    python3 super_pi.py 5000 --loop       反复计算，制造持续 CPU 负载（Ctrl+C 结束）
    python3 super_pi.py 5000 --quiet      只打印耗时（做计时实验用）
"""
import os
import sys
import time

if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)

def arctan_inv(x, digits):
    """arctan(1/x) 的定点展开，返回 x 的 10^digits 倍整数"""
    one = 10 ** digits
    term = one // x
    total = term
    x2 = x * x
    n = 1
    sign = -1
    while term:
        term //= x2
        n += 2
        total += sign * (term // n)
        sign = -sign
    return total

def compute_pi(digits):
    """返回 (pi 的定点整数, 小数位数)"""
    guard = 10                     # 多算 10 位防止末位误差
    d = digits + guard
    pi_fixed = 16 * arctan_inv(5, d) - 4 * arctan_inv(239, d)
    return pi_fixed, digits

def main():
    digits = 5000
    loop = False
    quiet = False
    for a in sys.argv[1:]:
        if a == "--loop":
            loop = True
        elif a == "--quiet":
            quiet = True
        else:
            digits = int(a)

    n = 0
    while True:
        t0 = time.perf_counter()
        pi_fixed, d = compute_pi(digits)
        dt = time.perf_counter() - t0
        n += 1
        s = str(pi_fixed)
        if not quiet:
            print("pi(%d位) = %s.%s" % (digits, s[0], s[1:1 + digits]))
        print("第 %d 轮: 计算 %d 位耗时 %.3f 秒 (pid=%d)" % (n, digits, dt, os.getpid()))
        sys.stdout.flush()
        if not loop:
            break

if __name__ == "__main__":
    main()
