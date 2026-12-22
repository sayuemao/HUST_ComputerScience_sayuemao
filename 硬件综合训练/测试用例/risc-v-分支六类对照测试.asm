# 六类分支条件对照: 每条分支的 target = 下一条指令(offset 4), 故恒"落空/自跳", 只为观测 B
# x1=-1(0xFFFFFFFF) x2=1 x3=5 x4=5
.text
main:
  addi x1, x0, -1
  addi x2, x0, 1
  addi x3, x0, 5
  addi x4, x0, 5
  beq  x3, x4, P1      # 期望 B=1
P1:
  bne  x1, x2, P2      # 期望 B=1
P2:
  blt  x1, x2, P3      # 有符号 -1<1 -> 期望 B=1
P3:
  bge  x1, x2, P4      # 有符号 -1>=1 -> 期望 B=0
P4:
  bltu x2, x1, P5      # 无符号 1<0xFFFFFFFF -> 期望 B=1
P5:
  bgeu x2, x1, P6      # 无符号 1>=0xFFFFFFFF -> 期望 B=0
P6:
  bge  x2, x1, P7      # 有符号 1>=-1 -> 期望 B=1
P7:
  blt  x2, x1, P8      # 有符号 1<-1 -> 期望 B=0
P8:
  beq  x1, x2, P9      # 期望 B=0
P9:
  bne  x3, x4, PA      # 期望 B=0
PA:
  addi a0, x0, 0x38
  addi a7, x0, 34
  ecall
  addi a7, x0, 10
  ecall
