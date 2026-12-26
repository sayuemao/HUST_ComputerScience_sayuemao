#!/bin/bash
# collect.sh —— 一键跑完 实验1~6 的全部数据，结果存到 out/
# 用法: sudo bash collect.sh        （实验2 要给进程设 SCHED_RR，必须 root）
# 跑完你会得到 out/ 下一堆 txt，写报告直接查表，不用再手工抄屏幕
cd "$(dirname "$0")"
mkdir -p out
rm -f out/*.txt            # 清掉上一次的旧结果，避免统计到过期数据
[ -x ./burn ] || { echo "请先运行 bash build.sh"; exit 1; }

echo "[1/7] 环境信息"; bash env_report.sh > out/00-环境信息.txt 2>&1

echo "[2/7] 实验1：nice 值对 CPU 分配的影响（4 个负载进程 > 2 vCPU）"
for i in 1 2 3 4; do ./burn 200 >/dev/null 2>&1 & done
sleep 3
top -b -n 2 -d 1 2>/dev/null | grep -E '^\s*PID|burn' > out/exp1-a-四个进程nice0.txt
P1=$(pgrep -x burn | head -1)
if ! renice -n -10 -p "$P1" >/dev/null 2>&1; then
    echo "  !! 警告: 无法把 nice 设为 -10（需要 root 且内核允许 CAP_SYS_NICE）。"
    echo "  !! 本机这一步会被跳过，实验1 的 -10 数据请手动用 sudo renice 补，或只记录 +10/+19。"
fi
sleep 3
top -b -n 2 -d 1 2>/dev/null | grep -E '^\s*PID|burn' > out/exp1-b-其中一个nice-10.txt
P2=$(pgrep -x burn | grep -v "^$P1$" | head -1); renice -n 19 -p "$P2" >/dev/null
sleep 3
top -b -n 2 -d 1 2>/dev/null | grep -E '^\s*PID|burn' > out/exp1-c-一个-10一个19.txt
ps -o pid,ni,pri,cls,pcpu,comm -C burn > out/exp1-d-ps快照.txt
cat out/exp1-a-四个进程nice0.txt out/exp1-b-其中一个nice-10.txt out/exp1-c-一个-10一个19.txt
pkill -x burn; sleep 1

echo "[3/7] 实验2：调度策略计时（轻载+满载，各 5 次）"
bash bench.sh 40000 5 > out/exp2-调度策略计时.txt 2>&1
tail -n 20 out/exp2-调度策略计时.txt

echo "[4/7] 实验3：交互延迟（基线/满载/nice/SCHED_IDLE）"
bash lat.sh 30 > out/exp3-a-基线.txt 2>&1
for i in $(seq $(( $(nproc) * 3 ))); do ./burn 120 >/dev/null 2>&1 & done
sleep 2; bash lat.sh 30 > out/exp3-b-满载.txt 2>&1
pkill -x burn; sleep 1
for i in $(seq $(( $(nproc) * 3 ))); do nice -n 19 ./burn 120 >/dev/null 2>&1 & done
sleep 2; bash lat.sh 30 > out/exp3-c-nice19.txt 2>&1
pkill -x burn; sleep 1
for i in $(seq $(( $(nproc) * 3 ))); do chrt -i 0 ./burn 120 >/dev/null 2>&1 & done
sleep 2; bash lat.sh 30 > out/exp3-d-SCHED_IDLE.txt 2>&1
pkill -x burn

echo "[5/7] 实验4：竞态条件（无锁/加锁/满载无锁）"
{ for i in 1 2 3; do ./race; done; } > out/exp4-a-无锁.txt 2>&1
./race --lock > out/exp4-b-加锁.txt 2>&1
for i in $(seq $(( $(nproc) * 2 ))); do ./burn 60 >/dev/null 2>&1 & done
sleep 1; ./race > out/exp4-c-满载无锁.txt 2>&1
pkill -x burn
cat out/exp4-*.txt

echo "[6/7] 实验5：信号量 vs 纯互斥锁"
./sem_sync         > out/exp5-a-信号量.txt 2>&1
./sem_sync --mutex > out/exp5-b-纯互斥锁.txt 2>&1
head -1 out/exp5-a-信号量.txt; head -1 out/exp5-b-纯互斥锁.txt

echo "[7/7] 实验6：生产者-消费者 + 死锁演示"
./prod_consumer 200 2 2 5 > out/exp6-a-默认200_2_2_5.txt 2>&1
./prod_consumer 500 4 4 1 > out/exp6-b-500_4_4_缓冲区1.txt 2>&1
./prod_consumer 50 1 1 2 > out/exp6-c-50_1_1_缓冲区2.txt 2>&1
timeout 3 ./deadlock > out/exp6-d-死锁演示.txt 2>&1
echo "  死锁演示退出码=$? (124=超时未结束=死锁成功复现)" | tee -a out/exp6-d-死锁演示.txt
tail -1 out/exp6-a-默认200_2_2_5.txt; tail -1 out/exp6-b-500_4_4_缓冲区1.txt; tail -1 out/exp6-c-50_1_1_缓冲区2.txt

# 若用 sudo 运行，把 out/ 归还给普通用户，方便后续编辑
[ -n "${SUDO_USER:-}" ] && chown -R "$SUDO_USER":"$SUDO_USER" out 2>/dev/null
echo
echo "== 完成，数据都在 ~/osxp/out/ 下 =="
ls -1 out/
