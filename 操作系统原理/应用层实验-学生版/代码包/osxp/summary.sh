#!/bin/bash
# summary.sh —— 把 out/ 里的关键数字浓缩成"一屏"，方便一次截图贴进报告
cd "$(dirname "$0")" || exit 1
[ -d out ] || { echo "还没有 out/，先跑 sudo bash collect.sh"; exit 1; }

echo "================= 实验1: nice 值对 CPU 分配的影响 (4 进程 / 2 vCPU) ================="
echo "[1-a 全部 nice=0]"; awk 'NR>1 && /burn/{printf "  PID %-6s NI %-4s CPU %s%%\n",$1,$4,$9}' out/exp1-a-*.txt 2>/dev/null | tail -4
echo "[1-b 其中一个 renice -10]"; awk 'NR>1 && /burn/{printf "  PID %-6s NI %-4s CPU %s%%\n",$1,$4,$9}' out/exp1-b-*.txt 2>/dev/null | tail -4
echo "[1-c 再有一个 renice +19]"; awk 'NR>1 && /burn/{printf "  PID %-6s NI %-4s CPU %s%%\n",$1,$4,$9}' out/exp1-c-*.txt 2>/dev/null | tail -4

echo; echo "================= 实验2: 调度策略（40000 位 pi，各 5 次） ================="
grep -E '阶段|平均' out/exp2-*.txt 2>/dev/null || cat out/exp2-*.txt 2>/dev/null

echo; echo "================= 实验3: 交互延迟（fork+exec，微秒） ================="
printf '  基线                 %s\n' "$(cat out/exp3-a-*.txt 2>/dev/null)"
printf '  满载（%d 个 nice0）   %s\n' "$(($(nproc)*3))" "$(cat out/exp3-b-*.txt 2>/dev/null)"
printf '  满载但 nice=19       %s\n' "$(cat out/exp3-c-*.txt 2>/dev/null)"
printf '  满载但 SCHED_IDLE    %s\n' "$(cat out/exp3-d-*.txt 2>/dev/null)"

echo; echo "================= 实验4: 竞态条件（10 线程 × 200 万次） ================="
cat out/exp4-*.txt 2>/dev/null

echo; echo "================= 实验5: 信号量 vs 纯互斥锁 ================="
head -1 out/exp5-a-*.txt 2>/dev/null
head -1 out/exp5-b-*.txt 2>/dev/null

echo; echo "================= 实验6: 生产者-消费者 ================="
tail -1 out/exp6-a-*.txt 2>/dev/null
tail -1 out/exp6-b-*.txt 2>/dev/null
tail -1 out/exp6-c-*.txt 2>/dev/null
tail -1 out/exp6-d-*.txt 2>/dev/null
