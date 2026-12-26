#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <ucontext.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <string.h>

#define MAX_THREADS 3
#define STACK_SIZE  (1024 * 1024)   /* 每个线程 1MB 栈空间 */

/* 用户级线程状态 */
typedef enum {
    THREAD_READY,
    THREAD_RUNNING,
    THREAD_FINISHED
} thread_state_t;

/* 用户级线程控制块（TCB） */
typedef struct {
    int                 tid;            /* 用户级线程编号 */
    ucontext_t          context;        /* 上下文 */
    char               *stack;          /* 独立栈空间 */
    thread_state_t      state;          /* 线程状态 */
} uthread_t;

/* 全局调度器状态 */
static uthread_t    threads[MAX_THREADS];
static int          current_tid = -1;   /* 当前运行的用户级线程 */
static ucontext_t   main_context;       /* 主线程上下文 */
static int          thread_count = 0;

/* 获取内核线程 ID（LWP，Light Weight Process） */
static pid_t get_kernel_tid(void) {
    return syscall(SYS_gettid);
}

/* 用户级线程的入口包装函数 */
static void thread_wrapper(int tid);

/* 初始化用户级线程 */
int uthread_create(void (*func)(void), int tid) {
    if (tid < 0 || tid >= MAX_THREADS) {
        fprintf(stderr, "错误：线程编号 %d 超出范围\n", tid);
        return -1;
    }

    uthread_t *t = &threads[tid];
    t->tid   = tid;
    t->state = THREAD_READY;

    /* 1) TODO: 为每个用户级线程分配独立栈空间 */
    t->stack = malloc(STACK_SIZE);
    if (!t->stack) { perror("malloc stack"); return -1; }

    /* 2) TODO: 获取当前上下文，作为新线程上下文的基础 */
    if (getcontext(&t->context) == -1) { perror("getcontext"); return -1; }

    /* 3) TODO: 设置新线程的栈空间 */
    t->context.uc_stack.ss_sp   = t->stack;      /* 低地址 */
    t->context.uc_stack.ss_size = STACK_SIZE;    /* 大小 */
    t->context.uc_link = &main_context;


    /*
     * 4) TODO: makecontext：修改上下文，使其从指定函数开始执行
     */
    makecontext(&t->context, (void (*)(void))thread_wrapper, 1, tid);

    /* 设置线程实际执行的用户函数 */
    /* 我们用全局数组保存函数指针，wrapper 中调用 */
    thread_count++;
    return 0;
}


/* 保存用户函数的指针 */
static void (*user_funcs[MAX_THREADS])(void);

static void thread_wrapper(int tid) {
    /* 打印线程启动信息 */
    printf("[线程 %d] 启动 | PID=%d | 内核TID=%ld | 用户级TID=%d\n",
           tid, getpid(), (long)get_kernel_tid(), tid);

    /* 执行用户指定的线程函数 */
    if (user_funcs[tid] != NULL) {
        user_funcs[tid]();
    }

    /* 线程结束 */
    threads[tid].state = THREAD_FINISHED;
    printf("[线程 %d] 执行完毕，状态设为 FINISHED\n", tid);

    /* TODO: 切回主上下文，让调度器决定下一步 */
    swapcontext(&threads[tid].context, &main_context);
}


/* 3) TODO: 显式 yield()：协作式切换 */
void yield(void) {
    int cur = current_tid;
    if (cur < 0) return;
    threads[cur].state = THREAD_READY;                    /* 标记可再次调度 */
    swapcontext(&threads[cur].context, &main_context);    /* 存档 + 回调度器 */
}


/* ===================== 用户线程函数 ===================== */

void thread_func_0(void) {
    for (int i = 1; i <= 3; i++) {
        printf("  [线程 0] 正在执行... 步骤 %d/3 | PID=%d | 内核TID=%ld\n",
               i, getpid(), (long)get_kernel_tid());
        yield();  /* 主动让出 CPU */
    }
}

void thread_func_1(void) {
    for (int i = 1; i <= 3; i++) {
        printf("  [线程 1] 正在执行... 步骤 %d/3 | PID=%d | 内核TID=%ld\n",
               i, getpid(), (long)get_kernel_tid());
        yield();
    }
}

void thread_func_2(void) {
    for (int i = 1; i <= 3; i++) {
        printf("  [线程 2] 正在执行... 步骤 %d/3 | PID=%d | 内核TID=%ld\n",
               i, getpid(), (long)get_kernel_tid());
        yield();
    }
}

/* ===================== 调度器 ===================== */

void scheduler_run(void) {
    printf("\n========== 调度器启动 ==========\n");
    printf("主进程 PID=%d | 主内核TID=%ld\n\n", getpid(), (long)get_kernel_tid());

    int finished_count = 0;

    while (finished_count < thread_count) {
        finished_count = 0;
        int runnable = -1;

        /* 找一个 READY 状态的线程 */
        for (int i = 0; i < MAX_THREADS; i++) {
            if (threads[i].state == THREAD_FINISHED) {
                finished_count++;
            } else if (threads[i].state == THREAD_READY && runnable == -1) {
                runnable = i;
            }
        }

        if (runnable == -1) {
            /* 所有线程都完成了 */
            break;
        }

        /* 切换到选中的线程 */
        threads[runnable].state = THREAD_RUNNING;
        current_tid = runnable;
        printf("[调度器] 切换到 [线程 %d]\n", runnable);

        // TODO: swapcontext：保存当前上下文，恢复目标上下文
        swapcontext(&main_context, &threads[runnable].context);   /* 跳到线程 */

        /* 线程 yield 或结束后会回到这里 */
        printf("[调度器] 从 [线程 %d] 返回\n", runnable);
    }

    printf("\n========== 所有用户级线程执行完毕 ==========\n");
}

/* ===================== 主函数 ===================== */

int main(void) {
    /* 清空函数指针数组 */
    memset(user_funcs, 0, sizeof(user_funcs));

    /* 注册三个用户级线程 */
    user_funcs[0] = thread_func_0;
    user_funcs[1] = thread_func_1;
    user_funcs[2] = thread_func_2;

    /* 创建用户级线程 */
    for (int i = 0; i < MAX_THREADS; i++) {
        if (uthread_create(user_funcs[i], i) != 0) {
            fprintf(stderr, "创建线程 %d 失败\n", i);
            return 1;
        }
        printf("[主线程] 已创建用户级线程 %d，栈空间=%p，大小=%d bytes\n",
               i, (void *)threads[i].stack, STACK_SIZE);
    }

    printf("\n");

    /* 运行调度器 */
    scheduler_run();

    /* 清理栈空间 */
    for (int i = 0; i < MAX_THREADS; i++) {
        free(threads[i].stack);
    }

    return 0;
}
               