/* sem_sync.c —— 用信号量实现"线程严格按 A->B->C 顺序执行"的同步
 * 用法: ./sem_sync              信号量版本（每轮严格 A->B->C）
 *       ./sem_sync --mutex      只用互斥锁的版本（顺序无法保证）
 *
 * 结论预告:
 *   - 互斥锁(mutex)只保证"互斥"，谁先拿到锁是随机的 -> 顺序不保证;
 *   - 信号量(semaphore)可以表达"先后次序"（用 0/1 计数当同步信号），
 *     这正是 mutex 做不到的地方：mutex 管"不许同时进"，信号量管"必须轮到谁"。
 */
#include <pthread.h>
#include <semaphore.h>
#include <stdio.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define ROUNDS 10

static int use_mutex = 0;

/* ---- 信号量：s[0] 让 A 先跑，s[1] 由 A 唤醒 B，s[2] 由 B 唤醒 C ---- */
static sem_t s[3];

/* ---- 互斥锁版本用的锁 ---- */
static pthread_mutex_t mtx = PTHREAD_MUTEX_INITIALIZER;

/* ---- 记录每轮的实际顺序（两种模式共用，保护锁单列） ---- */
static pthread_mutex_t rec_mtx = PTHREAD_MUTEX_INITIALIZER;
static char order[ROUNDS][4];
static int  pos[ROUNDS];

static void record(int round, char who)
{
    pthread_mutex_lock(&rec_mtx);
    if (pos[round] < 3)
        order[round][pos[round]++] = who;
    pthread_mutex_unlock(&rec_mtx);
}

static void work(int me)
{
    for (int r = 0; r < ROUNDS; r++) {
        if (use_mutex) {
            usleep(rand() % 2000);            /* 随机到达，模拟真实的竞争 */
            pthread_mutex_lock(&mtx);
            record(r, 'A' + me);
            usleep(1000);                     /* 持锁 1ms，模拟"在临界区里干活" */
            pthread_mutex_unlock(&mtx);
        } else {
            sem_wait(&s[me]);                 /* 等我前面那位发信号 */
            record(r, 'A' + me);
            usleep(1000);
            sem_post(&s[(me + 1) % 3]);       /* 通知下一位 */
        }
    }
}

static void *thr(void *arg)
{
    work((int)(long)arg);
    return NULL;
}

int main(int argc, char **argv)
{
    for (int i = 1; i < argc; i++)
        if (strcmp(argv[i], "--mutex") == 0)
            use_mutex = 1;

    srand((unsigned)time(NULL) ^ (unsigned)getpid());
    memset(pos, 0, sizeof(pos));
    for (int i = 0; i < 3; i++)
        sem_init(&s[i], 0, i == 0 ? 1 : 0);   /* 只有 s[0] 初始为 1 */

    pthread_t t[3];
    for (long i = 0; i < 3; i++)
        pthread_create(&t[i], NULL, thr, (void *)i);
    for (int i = 0; i < 3; i++)
        pthread_join(t[i], NULL);

    int bad = 0;
    for (int r = 0; r < ROUNDS; r++)
        if (strcmp(order[r], "ABC") != 0)
            bad++;
    printf("模式=%s  轮数=%d  顺序不为ABC的轮数=%d\n",
           use_mutex ? "MUTEX-ONLY" : "SEMAPHORE", ROUNDS, bad);
    for (int r = 0; r < ROUNDS; r++)
        printf("  第 %2d 轮: %s\n", r + 1, order[r]);
    return 0;
}
