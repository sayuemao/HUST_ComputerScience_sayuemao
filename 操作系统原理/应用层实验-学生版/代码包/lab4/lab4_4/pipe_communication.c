#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/wait.h>
#include <errno.h>
#include <signal.h>

/* 实验4 - 管道通信程序
 * 功能：使用管道在父子进程之间传递字符串，
 *       并观察读端、写端关闭后对通信行为的影响。
 */

#define BUF_SIZE 256

/* 功能1：父子进程通过管道传递字符串 */
void demo_basic_pipe(void)
{
    /* pipefd[0]为读端, pipefd[1]为写端 */
    int pipefd[2];                      /* 骨架漏了这一行，必须补 */
    pid_t pid;
    char buf[BUF_SIZE];
    const char *msg = "Hello from Parent Process!";

    printf("\n=== 1. 基本管道通信（父子进程传递字符串） ===\n");

    if (pipe(pipefd) == -1) {
        perror("pipe");
        exit(EXIT_FAILURE);
    }

    pid = fork();
    if (pid < 0) {
        perror("fork");
        exit(EXIT_FAILURE);
    }

    if (pid == 0) {
        /* TODO: 子进程：关闭写端，从读端读取 */
        close(pipefd[1]);
        ssize_t n = read(pipefd[0], buf, sizeof(buf) - 1);
        if (n > 0) {
            buf[n] = '\0';
            printf("[子进程] 收到 %zd 字节: %s\n", n, buf);
        } else if (n == 0) {
            printf("[子进程] read 返回 0（EOF）\n");
        }
        close(pipefd[0]);
        exit(0);
    } else {
        /* TODO: 父进程：关闭读端，向写端写入 */
        close(pipefd[0]);
        write(pipefd[1], msg, strlen(msg));
        printf("[父进程] 已发送: %s\n", msg);
        close(pipefd[1]);       /* 关写端 → 子进程 read 才会返回 0 */
        wait(NULL);
    }
}

/* 功能2：观察关闭写端后 read 的行为 */
void demo_write_end_closed(void)
{
    int pipefd[2];
    pid_t pid;
    char buf[BUF_SIZE];

    printf("\n=== 2. 观察关闭写端后的影响 ===\n");

    if (pipe(pipefd) == -1) {
        perror("pipe");
        return;
    }

    pid = fork();
    if (pid == 0) {
        /* TODO: 子进程：关闭写端，等待读取 */
        close(pipefd[1]);
        printf("[子进程] 写端已关闭，开始 read（会阻塞等数据）...\n");
        ssize_t n = read(pipefd[0], buf, sizeof(buf) - 1);
        if (n > 0) { buf[n] = '\0'; printf("[子进程] 读到 %zd 字节: %s\n", n, buf); }
        else if (n == 0) printf("[子进程] read 返回 0：所有写端关闭，EOF\n");
        close(pipefd[0]);
        exit(0);
    } else {
        /* TODO: 父进程：写入数据后立即关闭写端 */
        close(pipefd[0]);
        sleep(1);                            /* 让子进程先进 read 阻塞 */
        printf("[父进程] 写入数据，然后立即关闭写端\n");
        write(pipefd[1], "data-before-close", 17);
        close(pipefd[1]);                    /* 关键：关掉最后一个写端 */
        wait(NULL);
    }
}

/* 功能3：观察关闭读端后 write 的行为（触发 SIGPIPE） */
void demo_read_end_closed(void)
{
    int pipefd[2];
    pid_t pid;

    printf("\n=== 3. 观察关闭读端后的影响（SIGPIPE） ===\n");
    printf("说明：当管道所有读端都关闭后，继续 write 会触发 SIGPIPE 信号，导致进程终止。\n");

    if (pipe(pipefd) == -1) {
        perror("pipe");
        return;
    }

    pid = fork();
    if (pid == 0) {
        /* TODO: 子进程：关闭读端和写端后立刻退出 */
        close(pipefd[0]);
        close(pipefd[1]);
        printf("[子进程] 已关闭读端和写端，退出\n");
        exit(0);
    } else {
        /* TODO: 父进程：故意保持写端打开，等待子进程先关闭读端 */
        close(pipefd[0]);              /* 父也关掉自己那份读端 */
        sleep(1);                       /* 等子进程先退，此时管道已无读端 */
        printf("[父进程] 管道无读端，尝试 write...\n");
        ssize_t n = write(pipefd[1], "x", 1);
        if (n < 0) perror("[父进程] write 失败");     /* 期望 EPIPE */
        else       printf("[父进程] write 返回 %zd（不应发生）\n", n);
        close(pipefd[1]);
        wait(NULL);
    }
}

int main(void)
{
    /* 忽略 SIGPIPE，让 write 在 broken pipe 时返回 -1 而不是终止进程 */
    signal(SIGPIPE, SIG_IGN);

    printf("========================================\n");
    printf("  实验4 - 管道通信（进程间通信）\n");
    printf("========================================\n");

    demo_basic_pipe();
    demo_write_end_closed();      /* 取消注释 */
    demo_read_end_closed();       /* 取消注释 */

    printf("\n========================================\n");
    printf("  管道通信实验结束\n");
    printf("========================================\n");
    return 0;
}
