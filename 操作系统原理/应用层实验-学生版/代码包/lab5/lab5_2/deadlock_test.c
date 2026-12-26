#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>
#include <unistd.h>

// 定义两个互斥量
pthread_mutex_t mutex1 = PTHREAD_MUTEX_INITIALIZER;
pthread_mutex_t mutex2 = PTHREAD_MUTEX_INITIALIZER;

// 线程A：先申请 mutex1，再申请 mutex2
void* threadA_func(void* arg) {
    printf("线程A: 尝试申请 mutex1...\n");
    pthread_mutex_lock(&mutex1);
    printf("线程A: 成功获得 mutex1\n");

    sleep(1);  // 故意延迟，增加死锁概率

    printf("线程A: 尝试申请 mutex2...\n");
    pthread_mutex_lock(&mutex2);
    printf("线程A: 成功获得 mutex2\n");

    // 临界区操作
    printf("线程A: 正在执行临界区操作...\n");
    sleep(1);

    pthread_mutex_unlock(&mutex2);
    printf("线程A: 释放 mutex2\n");
    pthread_mutex_unlock(&mutex1);
    printf("线程A: 释放 mutex1\n");

    return NULL;
}

// 线程B：先申请 mutex2，再申请 mutex1
void* threadB_func(void* arg) {
    printf("线程B: 尝试申请 mutex2...\n");
    pthread_mutex_lock(&mutex2);
    printf("线程B: 成功获得 mutex2\n");

    sleep(1);  // 故意延迟，增加死锁概率

    printf("线程B: 尝试申请 mutex1...\n");
    pthread_mutex_lock(&mutex1);
    printf("线程B: 成功获得 mutex1\n");

    // 临界区操作
    printf("线程B: 正在执行临界区操作...\n");
    sleep(1);

    pthread_mutex_unlock(&mutex1);
    printf("线程B: 释放 mutex1\n");
    pthread_mutex_unlock(&mutex2);
    printf("线程B: 释放 mutex2\n");

    return NULL;
}

int main() {
    pthread_t threadA, threadB;

    printf("=== 死锁演示程序 ===\n\n");

    // 创建两个线程
    pthread_create(&threadA, NULL, threadA_func, NULL);
    pthread_create(&threadB, NULL, threadB_func, NULL);

    // 等待线程结束（如果发生死锁，这里会永远等待）
    pthread_join(threadA, NULL);
    pthread_join(threadB, NULL);

    printf("\n=== 程序正常结束 ===\n");
    return 0;
}