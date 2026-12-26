#!/bin/bash
# lat.sh —— 测量"启动一条命令并等它结束"的延迟（fork+exec 往返），单位微秒
# 用法: bash lat.sh [次数]   默认 30 次
# 用途: 实验 3 用它把"交互卡不卡"变成可比较的数字
N=${1:-30}
sum=0
max=0
for i in $(seq "$N"); do
    a=${EPOCHREALTIME/./}          # bash 内置变量，精确到微秒，不用再 fork 一个 date
    /bin/true
    b=${EPOCHREALTIME/./}
    d=$(( b - a ))
    sum=$(( sum + d ))
    [ "$d" -gt "$max" ] && max=$d
done
echo "平均 $(( sum / N )) 微秒   最大 ${max} 微秒   (N=$N)"
