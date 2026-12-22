# 构造分支转发冒险: beq 依赖刚写回(EX/MEM/WB)的寄存器, 测试 B 是否在 ID 段及时有效
.text
main:
  addi x1, x0, 7
  addi x2, x0, 7
  # x1,x2 在 EX 时, 下面 beq 在 ID -> 需要 EX->ID 转发
  beq  x1, x2, taken     # 期望 taken
  addi x3, x0, 99        # 应被跳过
  addi x4, x0, 98        # 应被跳过
taken:
  addi x5, x0, 1
  # 再来一组: MEM->ID 转发
  add  x6, x1, x2
  beq  x6, x6, taken2    # 期望 taken (x6==x6)
  addi x7, x0, 55        # 跳过
taken2:
  addi x8, x0, 2
  # ecall 打印并停机
  addi a0, x0, 0x38
  addi a7, x0, 34
  ecall
  addi a7, x0, 10
  ecall
