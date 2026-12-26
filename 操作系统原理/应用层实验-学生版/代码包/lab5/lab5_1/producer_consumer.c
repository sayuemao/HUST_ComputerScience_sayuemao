/*
 * 生产者-消费者问题 - 正确版本（含完整同步）
 * 编译: gcc -o producer_consumer_correct producer_consumer_correct.c -pthread
 * 运行: ./producer_consumer_correct
 */

#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>
#include <semaphore.h>
#include <unistd.h>

#define BUFFER_SIZE 5      // 缓冲区大小
#define PRODUCE_COUNT 20   // 总共要生产的物品数

// 共享缓冲区
int buffer[BUFFER_SIZE];
int in = 0;   // 生产者放入位置
int out = 0;  // 消费者取出位置

// 同步工具
sem_t empty;  // 记录空槽位数，初值为 BUFFER_SIZE
sem_t full;   // 记录满槽位数，初值为 0
sem_t mutex;  // 互斥量，保护对缓冲区的互斥访问，初值为 1

// 生产者线程函数
void *producer(void *arg) {
    int id = *(int *)arg;
    for (int i = 0; i < PRODUCE_COUNT; i++) {
        int item = i + 1;  // 要生产的物品

        // ========== TODO: 同步：等待空槽位 ==========
        sem_wait(&empty);

        // ========== TODO: 互斥：进入临界区 ==========
        sem_wait(&mutex);

        // 临界区：访问共享缓冲区
        buffer[in] = item;
        printf("[生产者 %d] 生产物品 %d 到 buffer[%d]\n", id, item, in);
        in = (in + 1) % BUFFER_SIZE;

        // ========== TODO: 互斥：退出临界区 ==========
        sem_post(&mutex);

        // ========== TODO: 同步：增加满槽位计数 ==========
        sem_post(&full);

        usleep(100000);  // 模拟生产耗时
    }
    printf("[生产者 %d] 生产结束\n", id);
    pthread_exit(NULL);
}

// 消费者线程函数
void *consumer(void *arg) {
    int id = *(int *)arg;
    for (int i = 0; i < PRODUCE_COUNT; i++) {
        // ========== TODO: 同步：等待满槽位 ==========
        sem_wait(&full);

        // ========== TODO: 互斥：进入临界区 ==========
        sem_wait(&mutex);

        // 临界区：访问共享缓冲区
        int item = buffer[out];
        printf("[消费者 %d] 从 buffer[%d] 消费物品 %d\n", id, out, item);
        buffer[out] = -1;  // 清空该位置
        out = (out + 1) % BUFFER_SIZE;

        // ========== TODO: 互斥：退出临界区 ==========
        sem_post(&mutex);

        // ========== TODO: 同步：增加空槽位计数 ==========
        sem_post(&empty);

        usleep(150000);  // 模拟消费耗时
    }
    printf("[消费者 %d] 消费结束\n", id);
    pthread_exit(NULL);
}

int main() {
    pthread_t prod_tid, cons_tid;
    int prod_id = 1, cons_id = 1;

    // 初始化信号量
    sem_init(&empty, 0, BUFFER_SIZE);  // 初始空槽位数 = BUFFER_SIZE
    sem_init(&full, 0, 0);             // 初始满槽位数 = 0
    sem_init(&mutex, 0, 1);            // 互斥量初值为 1

    printf("=== 生产者-消费者问题（正确版本）===\n");
    printf("缓冲区大小: %d, 生产/消费次数: %d\n\n", BUFFER_SIZE, PRODUCE_COUNT);

    // 创建生产者和消费者线程
    pthread_create(&prod_tid, NULL, producer, &prod_id);
    pthread_create(&cons_tid, NULL, consumer, &cons_id);

    // 等待线程结束
    pthread_join(prod_tid, NULL);
    pthread_join(cons_tid, NULL);

    // 销毁信号量
    sem_destroy(&empty);
    sem_destroy(&full);
    sem_destroy(&mutex);

    printf("\n=== 程序正常结束 ===\n");
    return 0;
}
