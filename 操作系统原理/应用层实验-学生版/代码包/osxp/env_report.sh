#!/bin/bash
# env_report.sh —— 一键采集实验环境信息（报告第 1 节直接用）
cd "$(dirname "$0")"
echo "############## 实验环境信息 $(date '+%Y-%m-%d %H:%M') ##############"
echo "--- 发行版 ---";      grep -E 'PRETTY_NAME|VERSION_ID' /etc/os-release
echo "--- 内核/架构 ---";   uname -srm; uname -a
echo "--- 虚拟化 ---";      systemd-detect-virt 2>/dev/null || echo "(无 systemd-detect-virt)"
echo "--- CPU ---";         lscpu | grep -E 'Model name|^CPU\(s\)|Thread|Core|Socket|Hypervisor|Virtualization|BogoMIPS|L3'
echo "--- 内存 ---";        free -h
echo "--- 磁盘根分区 ---";  df -h /
echo "--- 工具版本 ---"
echo -n "gcc       : "; gcc --version | head -1
echo -n "python3   : "; python3 --version
echo -n "chrt      : "; chrt --version | head -1
echo -n "util-linux: "; rpm -q util-linux 2>/dev/null || echo "(rpm 不可用)"
echo "--- RT 调度上限（实验2 的关键证据）---"
echo -n "sched_rt_runtime_us = "; cat /proc/sys/kernel/sched_rt_runtime_us
echo -n "sched_rt_period_us  = "; cat /proc/sys/kernel/sched_rt_period_us
echo "--- 负载 ---";        uptime
echo "############## 采集结束 ##############"
