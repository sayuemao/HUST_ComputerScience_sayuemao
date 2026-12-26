#!/bin/bash
# bench.sh —— 实验 2 自动计时
#   默认：SCHED_OTHER(CFS) vs SCHED_RR，轻载/满载各跑 N 次（需要 root）
#   若本机无法使用 RT（EPERM：内核开了 RT_GROUP_SCHED 或容器限制），自动降级为
#   「权重对照」nice 0 vs nice -10（同属 CFS，仍能说明优先级对 CPU 份额的影响）
# 用法: sudo bash bench.sh [位数] [每策略重复次数]      默认 40000 位、5 次
set -u
D=${1:-40000}
R=${2:-5}
SRC=super_pi.py

cd "$(dirname "$0")" || exit 1
[ -x ./burn ] || { echo "错误: 找不到 ./burn，请先 bash build.sh"; exit 1; }

RR_OK=1
chrt -r 10 true 2>/dev/null || RR_OK=0

# 降级模式要用 nice -10（需要 root）；不允许时明确说明，避免"看着有数其实没生效"
NICE_NEG_OK=1
nice -n -10 true 2>/dev/null || NICE_NEG_OK=0

t_run() {
    local t
    t=$( { TIMEFORMAT='%3R'; time "$@" >/dev/null 2>&1; } 2>&1 )
    echo "$t"
}

report() {
    awk -v l="$1" '{t+=$1; if($1>mx)mx=$1; n++} END{printf "%-16s 平均 %.2fs  最大 %.2fs  (n=%d)\n", l, t/n, mx, n}' "$2"
}

measure_chrt() {   # $1=标签 $2=chrt 参数
    local label=$1 args=$2 f i t
    f=$(mktemp)
    for i in $(seq "$R"); do
        t=$(t_run chrt $args python3 "$SRC" "$D" --quiet)
        printf '  %-16s 第%d次 %7ss\n' "$label" "$i" "$t"
        echo "$t" >> "$f"
    done
    report "$label" "$f"; rm -f "$f"
}

measure_nice() {   # $1=标签 $2=nice 值
    local label=$1 nv=$2 f i t
    f=$(mktemp)
    for i in $(seq "$R"); do
        t=$(t_run nice -n "$nv" python3 "$SRC" "$D" --quiet)
        printf '  %-16s 第%d次 %7ss\n' "$label" "$i" "$t"
        echo "$t" >> "$f"
    done
    report "$label" "$f"; rm -f "$f"
}

run_policies() {   # 两个阶段共用：RT 可用就比策略，不可用就比权重
    if [ "$RR_OK" -eq 1 ]; then
        measure_chrt "SCHED_OTHER(CFS)" "-o 0"
        measure_chrt "SCHED_RR"         "-r 10"
    else
        measure_nice "nice=0"   0
        if [ "$NICE_NEG_OK" -eq 1 ]; then
            measure_nice "nice=-10" -10
        else
            echo "  （本机不允许设置 nice=-10，跳过该行；报告只写 nice=0 的基线即可）"
        fi
        echo "  （+19 的饿死现象不在这里测：实验1 的 top 数据已经证明，40000 位跑 +19 要好几分钟）"
    fi
}

run_phase() {      # $1=阶段标题
    echo
    echo "$1"
    run_policies
}

echo "== 环境 =="
echo "vCPU=$(nproc)  位数=$D  每策略 $R 次"
echo "CPU: $(lscpu | awk -F': *' '/Model name/{print $2; exit}')"
if [ "$RR_OK" -eq 1 ]; then
    echo "调度模式: SCHED_OTHER(CFS) vs SCHED_RR（RT 可用）"
else
    echo "调度模式: RT 不可用(EPERM) → 自动降级为 nice 权重对照"
    echo "          常见原因: 内核 CONFIG_RT_GROUP_SCHED=y 且当前 cgroup 的 RT 预算为 0"
    echo "          报告写法见手册 11.1 节"
fi

run_phase "== 阶段 A: 轻载（系统空闲，只跑评测进程）=="

echo
echo "== 阶段 B: 满载（另起 $(( $(nproc) + 2 )) 个 CPU 密集进程，nice=0）=="
PIDS=""
for i in $(seq $(( $(nproc) + 2 ))); do
    ./burn 300 >/dev/null 2>&1 &
    PIDS="$PIDS $!"
done
sleep 2
echo "  负载 PID:$PIDS"
run_policies
kill $PIDS 2>/dev/null
wait 2>/dev/null
echo "  负载已结束"
