/* prod_consumer.c —— 信号量解决生产者-消费者问题（有界缓冲区）
 * 用法: ./prod_consumer [产品总数] [生产者数] [消费者数] [缓冲区大小]
 *       默认: 200 个产品, 2 生产者, 2 消费者, 缓冲区 5
 *
 * 三个信号量 + 一把锁，缺一不可:
 *   sem_empty  初值 = 缓冲区大小 -> 生产者"有空位才能放"
 *   sem_full   初值 = 0          -> 消费者"有产品才能取"
 *   mutex      保护 in/out 指针  -> 多个生产者/消费者不能同时改缓冲区
 * 关键: 生产者必须先等 empty 再拿 mutex（顺序反了就可能死锁，见 deadlock.c）
 */
#include <pthread.h>
#include <semaphore.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static long TOTAL = 200;          /* 产品总数 */
static int  NPROD = 2, NCONS = 2;
static int  BUFSZ = 5;

static int  *buf;
static int   in = 0, out = 0;
static sem_t sem_empty, sem_full;
static pthread_mutex_t mtx = PTHREAD_MUTEX_INITIALIZER;

static long produced = 0, consumed = 0, checksum_prod = 0, checksum_cons = 0;
static pthread_mutex_t stat_mtx = PTHREAD_MUTEX_INITIALIZER;

static void *producer(void *arg)
{
    int id = (int)(long)arg;
    while (1) {
        int v;
        pthread_mutex_lock(&stat_mtx);
        if (produced >= TOTAL) { pthread_mutex_unlock(&stat_mtx); break; }
        v = (int)(++produced);                    /* 产品编号 1..TOTAL */
        checksum_prod += v;
        pthread_mutex_unlock(&stat_mtx);

        sem_wait(&sem_empty);                     /* 等一个空位 */
        pthread_mutex_lock(&mtx);
        buf[in] = v;
        in = (in + 1) % BUFSZ;
        pthread_mutex_unlock(&mtx);
        sem_post(&sem_full);                      /* 通知有货了 */

        if (id == 0 && v % 50 == 0)
            printf("[生产者%d] 已生产 %d 个\n", id, v);
    }
    printf("[生产者%d] 退出\n", id);
    return NULL;
}

static void *consumer(void *arg)
{
    int id = (int)(long)arg;
    while (1) {
        int v;
        sem_wait(&sem_full);                      /* 等一个产品 */
        pthread_mutex_lock(&mtx);
        v = buf[out];
        out = (out + 1) % BUFSZ;
        pthread_mutex_unlock(&mtx);
        sem_post(&sem_empty);                     /* 让出一个空位 */

        if (v < 0) break;                         /* 毒丸: -1 表示收工 */
        pthread_mutex_lock(&stat_mtx);
        checksum_cons += v;
        consumed++;
        long c = consumed;
        pthread_mutex_unlock(&stat_mtx);
        if (c % 50 == 0)
            printf("[消费者%d] 已消费 %ld 个\n", id, c);
        usleep(200);                              /* 模拟处理耗时 */
    }
    printf("[消费者%d] 退出\n", id);
    return NULL;
}

int main(int argc, char **argv)
{
    if (argc > 1) TOTAL   = atol(argv[1]);
    if (argc > 2) NPROD   = atoi(argv[2]);
    if (argc > 3) NCONS   = atoi(argv[3]);
    if (argc > 4) BUFSZ   = atoi(argv[4]);
    if (BUFSZ < 1) BUFSZ = 1;

    buf = calloc(BUFSZ, sizeof(int));
    sem_init(&sem_empty, 0, BUFSZ);
    sem_init(&sem_full, 0, 0);

    pthread_t tp[16], tc[16];
    for (long i = 0; i < NPROD && i < 16; i++)
        pthread_create(&tp[i], NULL, producer, (void *)i);
    for (long i = 0; i < NCONS && i < 16; i++)
        pthread_create(&tc[i], NULL, consumer, (void *)i);

    for (int i = 0; i < NPROD && i < 16; i++) pthread_join(tp[i], NULL);
    /* 所有生产者结束后，投放 NCONS 个毒丸，消费者见 -1 退出 */
    for (int i = 0; i < NCONS && i < 16; i++) {
        sem_wait(&sem_empty);
        pthread_mutex_lock(&mtx);
        buf[in] = -1;
        in = (in + 1) % BUFSZ;
        pthread_mutex_unlock(&mtx);
        sem_post(&sem_full);
    }
    for (int i = 0; i < NCONS && i < 16; i++) pthread_join(tc[i], NULL);

    printf("---- 汇总 ----\n");
    printf("总数=%ld 生产者=%d 消费者=%d 缓冲区=%d\n", TOTAL, NPROD, NCONS, BUFSZ);
    printf("生产=%ld 消费=%ld 生产校验和=%ld 消费校验和=%ld -> %s\n",
           produced, consumed, checksum_prod, checksum_cons,
           (produced == consumed && checksum_prod == checksum_cons) ? "校验通过" : "校验失败");
    return (produced == consumed && checksum_prod == checksum_cons) ? 0 : 1;
}
