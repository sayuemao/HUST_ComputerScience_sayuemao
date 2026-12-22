# MEM->ID 转发冒险: beq 依赖的寄存器由 2 条指令之前写入(写回在 WB, 数据在 MEM)
# 若设计缺 MEM->ID 转发, B 会读旧值 -> 命中分支被判不命中 -> 溜进 EX
.text
main:
  addi x1, x0, 7
  addi x2, x0, 7
  addi x3, x0, 0      # filler: 使 x1/x2 落在 MEM 段
  beq  x1, x2, taken  # 期望命中退出; 若 B 读旧值则落空
  addi x4, x0, 99     # 落空才会执行
taken:
  addi x5, x0, 1
  addi a0, x0, 0x38
  addi a7, x0, 34
  ecall
  addi a7, x0, 10
  ecall
