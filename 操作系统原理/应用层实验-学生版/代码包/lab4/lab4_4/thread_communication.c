#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
#include <unistd.h>

/* 实验4 - 线程通信程序（银行账户系统）
 * 场景：多个线程（用户）同时对银行账户进行存款、取款、转账操作
 * 功能：
 *   1) 无锁存取款对比：展示数据竞争问题
 *   2) 互斥锁保护：单账户并发存取款
 *   3) 条件变量：余额不足时等待存款到账
 *   4) 多账户转账：多个互斥锁 + 死锁预防
 */

/* ==================== 银行账户结构 ==================== */

#define MAX_ACCOUNTS 10

typedef struct {
    int id;                 /* 账户ID */
    int balance;            /* 余额 */
    pthread_mutex_t lock;   /* 每个账户一把互斥锁 */
    pthread_cond_t  cond;   /* 条件变量：余额充足通知 */
} Account;

typedef struct {
    Account accounts[MAX_ACCOUNTS];
    int account_count;
} Bank;

static Bank bank;

/* 初始化银行系统 */
void bank_init(void)
{
    bank.account_count = 0;
    for (int i = 0; i < MAX_ACCOUNTS; i++) {
        bank.accounts[i].id = i;
        bank.accounts[i].balance = 0;
        pthread_mutex_init(&bank.accounts[i].lock, NULL);
        pthread_cond_init(&bank.accounts[i].cond, NULL);
    }
}

void bank_destroy(void)
{
    for (int i = 0; i < MAX_ACCOUNTS; i++) {
        pthread_mutex_destroy(&bank.accounts[i].lock);
        pthread_cond_destroy(&bank.accounts[i].cond);
    }
}

/* 创建账户并设置初始余额 */
void account_open(int id, int initial_balance)
{
    bank.accounts[id].balance = initial_balance;
    if (id + 1 > bank.account_count)
        bank.account_count = id + 1;
}

int account_balance(int id)
{
    return bank.accounts[id].balance;
}

/* ==================== 实验1：无锁 vs 有锁（单账户并发存取款） ==================== */

static int unsafe_balance = 0;

/* 无锁存款 */
void *unsafe_deposit(void *arg)
{
    int amount = *(int *)arg;
    for (int i = 0; i < 50000; i++) {
        unsafe_balance += amount;
    }
    return NULL;
}

/* 有锁存款 */
void *safe_deposit(void *arg)
{
    int amount = *(int *)arg;
    Account *acc = &bank.accounts[0];
    for (int i = 0; i < 50000; i++) {
        // TODO: 上锁
        pthread_mutex_lock(&acc->lock);
        acc->balance += amount;

        // TODO: 解锁
        pthread_mutex_unlock(&acc->lock);
    }
    return NULL;
}

void demo_lock_comparison(void)
{
    pthread_t t1, t2;
    int amount = 1;

    printf("\n=== 1. 无锁 vs 有锁：单账户并发存取款 ===\n");
    printf("两个线程各执行 50000 次 +1 操作，期望结果: 100000\n\n");

    /* 无锁测试 */
    unsafe_balance = 0;
    printf("[无锁] 开始并发存款...\n");
    pthread_create(&t1, NULL, unsafe_deposit, &amount);
    pthread_create(&t2, NULL, unsafe_deposit, &amount);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    printf("[无锁] 账户余额: %d  (期望值: 100000) -> %s\n",
           unsafe_balance,
           unsafe_balance == 100000 ? "正确" : "错误！发生数据竞争");

    /* 有锁测试 */
    account_open(0, 0);
    printf("\n[有锁] 开始并发存款...\n");
    pthread_create(&t1, NULL, safe_deposit, &amount);
    pthread_create(&t2, NULL, safe_deposit, &amount);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    printf("[有锁] 账户余额: %d  (期望值: 100000) -> %s\n",
           account_balance(0),
           account_balance(0) == 100000 ? "正确" : "错误");
}

/* ==================== 实验2：条件变量——余额不足时等待 ==================== */

typedef struct {
    int acc_id;
    int amount;
    int thread_id;
} op_arg;

/* 取款线程：如果余额不足则等待，直到有存款到账 */
void *withdraw_wait(void *arg)
{
    op_arg *oa = (op_arg *)arg;
    Account *acc = &bank.accounts[oa->acc_id];

    // TODO：上锁
    pthread_mutex_lock(&acc->lock);

    /* 余额不足，等待存款 */
    while (acc->balance < oa->amount) {
        printf("  [取款线程-%d] 余额 %d 不足，需取 %d，等待存款...\n",
               oa->thread_id, acc->balance, oa->amount);
        // TODO：等待存款
        pthread_cond_wait(&acc->cond, &acc->lock);
    }

    acc->balance -= oa->amount;
    printf("  [取款线程-%d] 取款 %d 成功！当前余额: %d\n",
           oa->thread_id, oa->amount, acc->balance);

    // TODO：解锁
    pthread_mutex_unlock(&acc->lock);
    return NULL;
}

/* 存款线程：存款后通知等待的取款线程 */
void *deposit_notify(void *arg)
{
    op_arg *oa = (op_arg *)arg;
    Account *acc = &bank.accounts[oa->acc_id];

    /* 模拟延迟：先让取款线程进入等待状态 */
    sleep(2);

    // TODO: 上锁
    pthread_mutex_lock(&acc->lock);

    acc->balance += oa->amount;
    printf("  [存款线程-%d] 存入 %d，当前余额: %d，通知等待的取款线程...\n",
           oa->thread_id, oa->amount, acc->balance);

    // TODO：唤醒所有等待取款的线程
    pthread_cond_broadcast(&acc->cond);

    // TODO: 解锁
    pthread_mutex_unlock(&acc->lock);
    return NULL;
}

void demo_condition_wait(void)
{
    pthread_t withdrawer1, withdrawer2, depositor;
    op_arg w1_arg = {1, 80, 1};   /* 取款线程1：取80 */
    op_arg w2_arg = {1, 50, 2};   /* 取款线程2：取50 */
    op_arg d_arg  = {1, 200, 0};  /* 存款线程：存200 */

    printf("\n=== 2. 条件变量：余额不足时等待存款到账 ===\n");
    printf("账户初始余额: 30\n");
    printf("取款线程1需要 80，取款线程2需要 50，存款线程 2秒后存入 200\n\n");

    account_open(1, 30);  /* 账户1，初始余额30 */

    pthread_create(&withdrawer1, NULL, withdraw_wait, &w1_arg);
    pthread_create(&withdrawer2, NULL, withdraw_wait, &w2_arg);
    usleep(100000);  /* 确保取款线程先运行 */
    pthread_create(&depositor, NULL, deposit_notify, &d_arg);

    pthread_join(withdrawer1, NULL);
    pthread_join(withdrawer2, NULL);
    pthread_join(depositor, NULL);

    printf("  最终余额: %d（初始30 + 存入200 - 取80 - 取50 = 100）\n",
           account_balance(1));
}

/* ==================== 实验3：多账户转账（多把锁 + 死锁预防） ==================== */

/*
 * 转账需要同时锁住两个账户（源账户和目标账户）。
 * 错误做法：先锁 from 再锁 to -> 如果线程A(1->2)和线程B(2->1)同时运行，会发生死锁！
 * 正确做法：始终按账户ID从小到大的顺序加锁，避免循环等待。
 */

/* 安全转账（按账户ID顺序加锁，防止死锁） */
int transfer_safe(int from_id, int to_id, int amount, int thread_id)
{
    Account *from = &bank.accounts[from_id];
    Account *to   = &bank.accounts[to_id];
    Account *first, *second;

    /* 按账户ID大小确定加锁顺序 */
    if (from_id < to_id) {
        first = from; second = to;
    } else {
        first = to; second = from;
    }

    // TODO: 上锁
    pthread_mutex_lock(&first->lock);
    pthread_mutex_lock(&second->lock);

    if (from->balance < amount) {
        printf("  [转账线程-%d] 账户%d余额 %d 不足，转账 %d 失败\n",
               thread_id, from_id, from->balance, amount);
        // TODO: 解锁
        pthread_mutex_unlock(&second->lock);
        pthread_mutex_unlock(&first->lock);
        return -1;
    }

    from->balance -= amount;
    to->balance   += amount;
    printf("  [转账线程-%d] 账户%d -> 账户%d 转账 %d 元成功 "
           "(余额: 账户%d=%d, 账户%d=%d)\n",
           thread_id, from_id, to_id, amount,
           from_id, from->balance, to_id, to->balance);

    // TODO：解锁
    pthread_mutex_unlock(&second->lock);
    pthread_mutex_unlock(&first->lock);
    return 0;
}

/* 转账线程参数 */
typedef struct {
    int from;
    int to;
    int amount;
    int tid;
    int times;
} transfer_arg;

void *transfer_thread(void *arg)
{
    transfer_arg *ta = (transfer_arg *)arg;
    for (int i = 0; i < ta->times; i++) {
        transfer_safe(ta->from, ta->to, ta->amount, ta->tid);
        usleep(50000);
    }
    return NULL;
}

void demo_transfer_deadlock_prevent(void)
{
    pthread_t t1, t2, t3, t4;
    int initial_total;

    printf("\n=== 3. 多账户转账（死锁预防：按顺序加锁） ===\n");
    printf("场景：4个线程并发互相转账（A<->B, A<->C, B<->C）\n");
    printf("通过按账户ID从小到大顺序加锁，避免循环等待导致的死锁\n\n");

    account_open(2, 1000);   /* 账户2: 1000元 */
    account_open(3, 1000);   /* 账户3: 1000元 */
    account_open(4, 1000);   /* 账户4: 1000元 */
    initial_total = 1000 + 1000 + 1000;
    printf("  初始余额: 账户2=%d, 账户3=%d, 账户4=%d, 总金额=%d\n",
           account_balance(2), account_balance(3), account_balance(4), initial_total);
    printf("  ----------------------------------------------------------\n");

    transfer_arg a1 = {2, 3, 10, 1, 20};   /* 线程1: 2->3 每次10元，转20次 */
    transfer_arg a2 = {3, 2, 10, 2, 20};   /* 线程2: 3->2 每次10元，转20次 */
    transfer_arg a3 = {2, 4, 20, 3, 10};   /* 线程3: 2->4 每次20元，转10次 */
    transfer_arg a4 = {4, 3, 15, 4, 10};   /* 线程4: 4->3 每次15元，转10次 */

    pthread_create(&t1, NULL, transfer_thread, &a1);
    pthread_create(&t2, NULL, transfer_thread, &a2);
    pthread_create(&t3, NULL, transfer_thread, &a3);
    pthread_create(&t4, NULL, transfer_thread, &a4);

    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    pthread_join(t3, NULL);
    pthread_join(t4, NULL);

    int final_total = account_balance(2) + account_balance(3) + account_balance(4);
    printf("  ----------------------------------------------------------\n");
    printf("  最终余额: 账户2=%d, 账户3=%d, 账户4=%d, 总金额=%d\n",
           account_balance(2), account_balance(3), account_balance(4), final_total);
    printf("  金额守恒验证: %s（总金额应为 %d）\n",
           final_total == initial_total ? "通过" : "失败！",
           initial_total);
}

/* ==================== 主函数 ==================== */

int main(void)
{
    printf("========================================\n");
    printf("  实验4 - 线程通信（银行账户系统）\n");
    printf("========================================\n");
    printf("场景：多个用户线程并发操作银行账户\n");
    printf("核心技术：共享变量 + 互斥锁 + 条件变量\n");

    bank_init();

    demo_lock_comparison();
    demo_condition_wait();
    demo_transfer_deadlock_prevent();

    bank_destroy();

    printf("\n========================================\n");
    printf("  线程通信实验结束\n");
    printf("========================================\n");
    return 0;
}
