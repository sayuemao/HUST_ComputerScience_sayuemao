/* race.c —— 10 个线程并发递增同一共享变量，观察竞态条件
 * 用法: ./race            不加锁（应出现"丢失更新"）
 *       ./race --lock     加互斥锁（结果必须等于期望值）
 *       ./race --lock 2000000   自定义每线程递增次数
 *
 * 关键点: counter++ 在机器层面是三条指令
 *          load  ->  add  ->  store
 * 不加锁时两条线程可能同时读到同一个旧值，各自 +1 再写回，
 * 于是两次自增只体现为一次 —— 这就是"丢失更新"(lost update)。
 */
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define NTHREADS 10

static volatile long counter = 0;              /* 共享变量，故意用 volatile */
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static int  use_lock = 0;                      /* 0=不加锁, 1=加锁 */
static long per_thread = 2000000;              /* 每个线程自增次数 */

static void *worker(void *arg)
{
    (void)arg;
    for (long i = 0; i < per_thread; i++) {
        if (use_lock) {
            pthread_mutex_lock(&lock);
            counter++;
            pthread_mutex_unlock(&lock);
        } else {
            counter++;                         /* 非原子：读-改-写 */
        }
    }
    return NULL;
}

int main(int argc, char **argv)
{
    pthread_t tid[NTHREADS];

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--lock") == 0)
            use_lock = 1;
        else
            per_thread = atol(argv[i]);
    }

    long expect = (long)NTHREADS * per_thread;

    for (int i = 0; i < NTHREADS; i++)
        if (pthread_create(&tid[i], NULL, worker, NULL) != 0) {
            perror("pthread_create");
            return 1;
        }
    for (int i = 0; i < NTHREADS; i++)
        pthread_join(tid[i], NULL);

    long lost = expect - counter;
    printf("模式=%s  每线程=%ld  期望=%ld  实际=%ld  丢失=%ld  正确率=%.2f%%\n",
           use_lock ? "MUTEX" : "NOLOCK", per_thread, expect,
           counter, lost, 100.0 * (double)counter / (double)expect);
    return 0;
}
