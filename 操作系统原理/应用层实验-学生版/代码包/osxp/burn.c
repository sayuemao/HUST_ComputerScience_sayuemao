/* burn.c —— 可控时长的 CPU 密集负载（浮点运算，防被编译器优化掉）
 * 用法: ./burn [秒数]     默认 60 秒
 * 作用: 实验 1/3 里制造"比 vCPU 数更多的就绪任务"
 */
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    double seconds = 60.0;
    if (argc > 1)
        seconds = atof(argv[1]);

    volatile double x = 1.0;      /* volatile 保证循环不被优化掉 */
    long long iters = 0;
    struct timespec t0, t1;

    clock_gettime(CLOCK_MONOTONIC, &t0);
    do {
        for (int i = 0; i < 1000; i++) {
            x = x * 1.0000001 + 0.000001;
            iters++;
        }
        clock_gettime(CLOCK_MONOTONIC, &t1);
    } while ((t1.tv_sec - t0.tv_sec) + (t1.tv_nsec - t0.tv_nsec) / 1e9 < seconds);

    printf("pid=%d 运行 %.0f 秒, 迭代 %lld 次, x=%.6f\n",
           (int)getpid(), seconds, iters, x);
    return 0;
}
