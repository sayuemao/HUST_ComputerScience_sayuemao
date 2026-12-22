# load-use 冒险 + 命中分支: lw 紧随其后 beq 依赖 lw 的结果(load-use hazard)
# 验证: 命中分支是否在 ID/EX 被及时冲刷, 还是因 pause 溜进 EX
.text
main:
  addi x2, x0, 0x100      # 基地址(小立即数)
  addi x1, x0, 100
  sw   x1, 0(x2)          # 存 100
  lw   x3, 0(x2)          # load x3 = 100  (在 EX/MEM 时下面 beq 在 ID)
  beq  x3, x1, taken      # 命中分支, 依赖 lw 结果 -> load-use 停顿
  addi x4, x0, 99         # 应被跳过
  addi x5, x0, 98         # 应被跳过
taken:
  addi x6, x0, 1
  addi a0, x0, 0x38
  addi a7, x0, 34
  ecall
  addi a7, x0, 10
  ecall
