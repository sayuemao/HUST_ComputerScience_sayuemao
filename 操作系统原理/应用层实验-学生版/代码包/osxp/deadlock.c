/* deadlock.c —— 故意制造死锁（实验 6 的反面教材）
 * 用法: timeout 3 ./deadlock ; echo "退出码=$?"
 * 预期: 3 秒后被 timeout 杀掉 -> 退出码 124 表示死死卡住（死锁复现成功）
 * 原理: 两个线程以相反顺序获取同一对锁（ABBA），互相等对方释放 -> 循环等待
 */
#include <pthread.h>
#include <stdio.h>
#include <unistd.h>

static pthread_mutex_t A = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t B = PTHREAD_MUTEX_INITIALIZER;

static void *t1(void *a)
{
    (void)a;
    pthread_mutex_lock(&A);
    printf("T1 拿到 A, 等 B\n"); fflush(stdout);
    usleep(100000);
    pthread_mutex_lock(&B);
    printf("T1 拿到 B（死锁没发生时才会看到这行）\n");
    pthread_mutex_unlock(&B); pthread_mutex_unlock(&A);
    return NULL;
}

static void *t2(void *a)
{
    (void)a;
    pthread_mutex_lock(&B);
    printf("T2 拿到 B, 等 A\n"); fflush(stdout);
    usleep(100000);
    pthread_mutex_lock(&A);
    printf("T2 拿到 A（死锁没发生时才会看到这行）\n");
    pthread_mutex_unlock(&A); pthread_mutex_unlock(&B);
    return NULL;
}

int main(void)
{
    pthread_t a, b;
    pthread_create(&a, NULL, t1, NULL);
    pthread_create(&b, NULL, t2, NULL);
    pthread_join(a, NULL);
    pthread_join(b, NULL);
    printf("没有死锁（不应该发生）\n");
    return 0;
}
