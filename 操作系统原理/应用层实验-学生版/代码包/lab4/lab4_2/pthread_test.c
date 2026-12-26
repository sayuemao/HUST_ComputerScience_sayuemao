#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>
#include <unistd.h>
#include <sys/syscall.h>

// 全局共享计数器
int shared_counter = 0;
const int INCREMENTS = 1000000;

// 线程工作函数 - 无锁
void* worker_no_lock(void* arg) {
    int thread_num = *(int*)arg;

    // 打印线程信息
    printf("[线程 %d] 进程PID: %d, 线程TID: %ld, 共享计数器地址: %p\n",
           thread_num, getpid(), (long)syscall(SYS_gettid), (void*)&shared_counter);

    // 无锁修改共享计数器
    for (int i = 0; i < INCREMENTS; i++) {
        shared_counter++;  // 非原子操作，存在竞态条件
    }

    printf("[线程 %d] 完成，计数器当前值: %d\n", thread_num, shared_counter);
    pthread_exit(NULL);
}

int main() {
    pthread_t tid1, tid2;
    int arg1 = 1, arg2 = 2;

    printf("=== 无锁版本实验 ===\n");
    printf("主进程PID: %d, 共享计数器初始地址: %p\n", getpid(), &shared_counter);
    printf("期望最终值: %d\n\n", INCREMENTS * 2);

    // 创建两个工作线程
    pthread_create(&tid1, NULL, worker_no_lock, &arg1);
    pthread_create(&tid2, NULL, worker_no_lock, &arg2);
    // 等待线程结束
    pthread_join(tid1, NULL);
    pthread_join(tid2, NULL);
    printf("\n最终计数器值: %d (期望: %d)\n", shared_counter, INCREMENTS * 2);
    if (shared_counter != INCREMENTS * 2) {
         printf("警告：计数器值不正确，发生了竞态条件！\n");
    }

    return 0;
}