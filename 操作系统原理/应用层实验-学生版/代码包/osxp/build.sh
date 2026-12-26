#!/bin/bash
# build.sh —— 一次编译全部程序 + 自检（约 3 秒）
set -e
cd "$(dirname "$0")"
echo "== 1/2 编译 =="
gcc -O2 -Wall -o burn          burn.c
gcc -O2 -Wall -pthread -o race         race.c
gcc -O2 -Wall -pthread -o sem_sync     sem_sync.c
gcc -O2 -Wall -pthread -o prod_consumer prod_consumer.c
gcc -O2 -Wall -pthread -o deadlock     deadlock.c
chmod +x bench.sh lat.sh env_report.sh collect.sh summary.sh 2>/dev/null || true
echo "== 2/2 自检（四行都要正常输出，不能有报错）=="
./race --lock 200000 | tail -1
./sem_sync | head -1
./prod_consumer 40 2 2 3 | tail -1
python3 super_pi.py 5000 --quiet
echo "== 全部就绪，可以开始做实验 =="
