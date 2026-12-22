.text
addi sp, zero, 2000       #内存堆栈初始化

#############################################################
#走马灯测?,测试addi,andi,slli,srli,srai,or,ori,nor,ecall  LED按走马灯方式来回显示数据
#############################################################
.text
START:

addi s0,zero,1 
slli s3, s0, 31      # s3=0x80000000
srai s3, s3, 31      # s3=0xFFFFFFFF   
add s0,zero,zero   # s0=0         
addi s2,zero,12 

addi s6,zero,8  #走马灯计数
zmd_loop:

addi s0, s0, 1    #计算下一个走马灯的数
andi s0, s0, 15  

#######################################
addi t0,zero,8    
addi t1,zero,1
left:

slli s3, s3, 4          #走马灯左移
or s3, s3, s0

add    a0,zero,s3       # display s3
addi   a7,zero,34       # system call for LED display 
ecall                   # display 

sub t0,t0,t1
bne t0,zero,left
#######################################

addi s0, s0, 1   #计算下一个走马灯的数
addi t6,zero,15
and s0, s0, t6
slli s0, s0, 28     

addi t0,zero,8
addi t1,zero,1

zmd_right:

srli s3, s3, 4  #走马灯右移
or s3, s3, s0

add    a0,zero,s3       # display s3
addi   a7,zero,34       # system call for LED display 
ecall                   # display 

sub t0,t0,t1
bne t0,zero,zmd_right
srli s0, s0, 28  
#######################################

sub s6,s6,t1
beq s6,zero, exit
j zmd_loop

exit:

add t0,zero,zero
xori t0,t0,-1      #test nor  ori
slli t0,t0,16
ori t0,t0,-1

add   a0,zero,t0       # display t0
addi   a7,zero,34      # system call for LED display 
ecall                   # display 

j START   # loop forever





 
InteruptProgram1:
#############################################################################################
#  exceptoin 1
#  使用?s6? s5?s4?s3?s0?a0?a7
#############################################################################################

################# 保护现场
sw a7, 0(sp)
addi sp, sp, 4
sw a0, 0(sp)
addi sp, sp, 4
sw s0, 0(sp)
addi sp, sp, 4
sw s3, 0(sp)
addi sp, sp, 4
sw s4, 0(sp)
addi sp, sp, 4
sw s5, 0(sp)
addi sp, sp, 4
sw s6, 0(sp)
addi sp, sp, 4


################# 开中断

csrrsi zero,0x4,1   #ustatus.MIE=1

################  中断服务

addi s6,zero,1       #中断?1,2,3   不同中断号显示值不一样
addi s4,zero,3       #循环次数初始值   
sltiu s5, s6, 2       #CCAB(C7):SLTIU  s6=1 -> s5=1, 与原addi s5,zero,1等值

IntLoop1:
add s0,zero,s6   

IntLeftShift1:       


slli s0, s0, 4  
or s3,s0,s4
add    a0,zero,s3       #display s0
addi   a7,zero,34         # display hex
ecall                

bne s0, zero, IntLeftShift1
sub s4,s4,s5     #循环次数递减
bne s4, zero, IntLoop1


################  CCAB 测试①：SLTIU  —— 无符号循环累加，滚到 0x1949
# 只用已保护的 s3/s4/s5/s6/a0/a7，末尾值留在 a0，LED 显示 0x1949
addi s5,zero,-1        # 步进 = -1
addi s6,zero,0         # 比较结果
addi s3,zero,0x19
slli s3,s3,8
addi s4,zero,0x97      # s3 = 0x1900, s4 = 0x97
CCAB_SLTIU_LP:
add a0,s3,s4           # 显示 0x1997 起逐次 +(-1)
addi a7,zero,34
ecall
add s4,s4,s5
sltiu s6,s4,0x49       # CCAB(C7) 核心：s4 < 0x49 ?
beq s6,zero,CCAB_SLTIU_LP


################  关中断

csrrci zero,0x4,1  #ustatus.MIE=0

################  恢复现场

addi sp, sp, -4
lw s6, 0(sp)
addi sp, sp, -4
lw s5, 0(sp)
addi sp, sp, -4
lw s4, 0(sp)
addi sp, sp, -4
lw s3, 0(sp)
addi sp, sp, -4
lw s0, 0(sp)
addi sp, sp, -4
lw a0, 0(sp)
addi sp, sp, -4
lw a7, 0(sp)
################  中断返回

uret              #同步开中断，uepc-->pc


InteruptProgram2:
#############################################################################################
#  exceptoin 2
#  使用?s6? s5?s4?s3?s0?a0?a7
#############################################################################################

################# 保护现场
sw a7, 0(sp)
addi sp, sp, 4
sw a0, 0(sp)
addi sp, sp, 4
sw s0, 0(sp)
addi sp, sp, 4
sw s3, 0(sp)
addi sp, sp, 4
sw s4, 0(sp)
addi sp, sp, 4
sw s5, 0(sp)
addi sp, sp, 4
sw s6, 0(sp)
addi sp, sp, 4

################# 开中断

csrrsi zero,0x4,1     #ustatus.MIE=1

################  中断服务


addi s6,zero,2       #中断?1,2,3   不同中断号显示值不一样
addi s4,zero,3       #循环次数初始值   
addi s5,zero,1       #计数器累加值
lhu s3, 0(sp)         #CCAB(A4):LHU  读栈顶(s3在此为死值,随后由 or s3,s0,s4 重算,行为不变)

IntLoop2:
add s0,zero,s6   

IntLeftShift2:       


slli s0, s0, 4  
or s3,s0,s4
add    a0,zero,s3       #display s0
addi   a7,zero,34         # display hex
ecall                 # we are out of here.   

bne s0, zero, IntLeftShift2
sub s4,s4,s5      #循环次数递减
bne s4, zero, IntLoop2


################  CCAB 测试②：LHU  —— 半字读取，末值滚到 0xC0BF
# 先把 0x84838281 起每 +0x04040404 写到 0..63，再从 0 起每次读半字
addi s3,zero,0         # 地址
addi s5,zero,16        # 写 16 次
addi s4,zero,0x84
slli s4,s4,8
addi s4,s4,0x83
addi s6,zero,0x04
slli s6,s6,8
addi s6,s6,0x04
slli s4,s4,8
addi s4,s4,0x82
slli s6,s6,8
addi s6,s6,0x04
slli s4,s4,8
addi s4,s4,0x81
slli s6,s6,8
addi s6,s6,0x04
CCAB_LHU_ST:
sw s4,0(s3)
add s4,s4,s6
addi s3,s3,4
addi s5,s5,-1
bne s5,zero,CCAB_LHU_ST
addi s5,zero,32
addi s3,zero,0
CCAB_LHU_LP:
lhu s4,0(s3)           # CCAB(A4) 核心
add a0,zero,s4
addi a7,zero,34
ecall
addi s3,s3,2
addi s5,s5,-1
bne s5,zero,CCAB_LHU_LP


################  关中断

csrrci zero,0x4,1  #ustatus.MIE=0

################  恢复现场
lw s6, -4(sp)         #CCAB腾位: 原 addi sp,-4 / lw s6,0(sp) / addi sp,-4 三拍并两拍
addi sp, sp, -8
lw s5, 0(sp)
addi sp, sp, -4
lw s4, 0(sp)
addi sp, sp, -4
lw s3, 0(sp)
addi sp, sp, -4
lw s0, 0(sp)
addi sp, sp, -4
lw a0, 0(sp)
addi sp, sp, -4
lw a7, 0(sp)

################  中断返回

uret              #同步开中断，uepc-->pc

InteruptProgram3:
#############################################################################################
#  exceptoin 3
#  使用?s6? s5?s4?s3?s0?a0?a7
#############################################################################################

################# 保护现场
sw a7, 0(sp)
addi sp, sp, 4
sw a0, 0(sp)
addi sp, sp, 4
sw s0, 0(sp)
addi sp, sp, 4
sw s3, 0(sp)
addi sp, sp, 4
sw s4, 0(sp)
addi sp, sp, 4
sw s5, 0(sp)
addi sp, sp, 4
sw s6, 0(sp)
addi sp, sp, 4

################# 开中断

csrrsi zero,0x4,1   #ustatus.MIE=1

################  中断服务

addi s6,zero,3       #中断?1,2,3   不同中断号显示值不一样
addi s4,zero,3       #循环次数初始值   
addi s5,zero,1       #计数器累加值

IntLoop:
add s0,zero,s6   

IntLeftShift:       

slli s0, s0, 4  
or s3,s0,s4
add    a0,zero,s3       #display s0
addi   a7,zero,34         # display hex
ecall                 # we are out of here.   

bne s0, zero, IntLeftShift
sub s4,s4,s5    #循环次数递减
bge s4, s5, IntLoop    #CCAB(B2):BGE  s4>=s5(1)时继续循环, s4=0时退出, 与原bne等价


################  CCAB 测试③：BGE  —— 有符号递减到 0
addi s3,zero,15
CCAB_BGE_LP:
add a0,zero,s3
addi a7,zero,34
ecall
addi s3,s3,-1
bge s3,zero,CCAB_BGE_LP   # CCAB(B2) 核心


################  关中断

csrrci zero,0x4,1  #ustatus.MIE=0

################  恢复现场

addi sp, sp, -4
lw s6, 0(sp)
addi sp, sp, -4
lw s5, 0(sp)
addi sp, sp, -4
lw s4, 0(sp)
addi sp, sp, -4
lw s3, 0(sp)
addi sp, sp, -4
lw s0, 0(sp)
addi sp, sp, -4
lw a0, 0(sp)
addi sp, sp, -4
lw a7, 0(sp)

################  中断返回

uret              #同步开中断，uepc-->pc
