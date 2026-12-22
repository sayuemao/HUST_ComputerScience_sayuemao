# 验证 BLT/BGE 的有符号语义: 用负数操作数
# blt: 有符号小于. -1 < 1 应为真(命中); 若走无符号则 0xFFFFFFFF < 1 为假(落空)
.text
main:
  addi x1, x0, -1       # x1 = 0xFFFFFFFF (有符号 -1)
  addi x2, x0, 1        # x2 = 1
  blt  x1, x2, La       # 有符号: -1 < 1 -> 命中
  addi x3, x0, 0x11     # 落空才执行(错)
La:
  bge  x2, x1, Lb       # 有符号: 1 >= -1 -> 命中
  addi x4, x0, 0x22     # 落空才执行(错)
Lb:
  bltu x2, x1, Lc       # 无符号: 1 < 0xFFFFFFFF -> 命中
  addi x5, x0, 0x33     # 落空才执行(错)
Lc:
  addi a0, x0, 0x38
  addi a7, x0, 34
  ecall
  addi a7, x0, 10
  ecall
