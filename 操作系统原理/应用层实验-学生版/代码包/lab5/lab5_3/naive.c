/**
 * 实验3-1: 普通共享变量版本
 * 生产者-消费者：展示数据竞争和内存重排序问题
 *
 * 编译: gcc -O2 -pthread naive.c -o naive
 * 运行: ./naive
 */

#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>
#include <unistd.h>

/* 普通共享变量 —— 没有任何同步保护 */
int shared_data = 0;       /* 生产者写入的数据 */
int flag = 0;              /* 标志变量：0=未就绪, 1=数据已就绪 */

/* 生产者线程：先写数据，再设标志 */
void *producer(void *arg)
{
    (void)arg;

    /* 模拟一些工作 */
    usleep(100);

    /* 生产者意图：先发布数据，再通知标志 */
    shared_data = 42;
    flag = 1;              

    return NULL;
}

/* 消费者线程：等待标志，再读数据 */
void *consumer(void *arg)
{
    (void)arg;

    
    while (flag == 0) {
        
    }

    /* 消费者期望：flag==1 时 shared_data 已经是42 */
    if (shared_data != 42) {
        printf("[BUG] 消费者读到 shared_data=%d, 期望 42!\n", shared_data);
    } else {
        printf("[OK] 消费者读到 shared_data=%d\n", shared_data);
    }

    return NULL;
}

int main(void)
{
    pthread_t t1, t2;

    printf("=== 普通共享变量版本 ===\n");
    printf("说明：此版本使用普通 int 变量，无原子操作，无内存屏障。\n");

    pthread_create(&t1, NULL, producer, NULL);
    pthread_create(&t2, NULL, consumer, NULL);

    pthread_join(t1, NULL);
    pthread_join(t2, NULL);

    return 0;
}