#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/types.h>
#include <sys/wait.h>

int main(void)
{
    pid_t pid;
    int status;

    printf("========== 父进程启动 ==========\n");
    printf("父进程 PID: %d, 父进程的父进程 PPID: %d\n", getpid(), getppid());
    printf("\n");

    /* 关键：fork 前必须 flush！
       否则父进程 printf 缓冲区里的内容会被子进程复制一份，
       exec 失败或子进程退出时再刷一次，同一行输出会出现两次。*/
    fflush(stdout);

    pid = fork();

    if (pid == 0) {
        /* ---------- 子进程 ---------- */
        printf("【子进程】 fork 返回值: %d（子进程里是 0）\n", pid);
        printf("【子进程】 我的 PID: %d, 我的父进程 PPID: %d\n", getpid(), getppid());
        printf("【子进程】 即将调用 exec 执行 child_prog ...\n\n");
        fflush(stdout);

        execlp("./child_prog", "child_prog", "hello", "from", "exec", (char *)NULL);

        /* 只有 exec 失败才会走到这里 */
        perror("execlp 失败");
        exit(127);
    }
    else if (pid > 0) {
        /* ---------- 父进程 ---------- */
        printf("【父进程】 fork 返回的子进程 PID: %d\n", pid);
        printf("【父进程】 我的 PID: %d, 我正在等待子进程结束...\n\n", getpid());

        pid_t w = wait(&status);
        printf("\n========== 子进程已结束 ==========\n");
        printf("【父进程】 wait() 返回的子进程 PID: %d\n", w);

        if (WIFEXITED(status))
            printf("【父进程】 子进程正常退出，退出码 = %d\n", WEXITSTATUS(status));
        else if (WIFSIGNALED(status))
            printf("【父进程】 子进程被信号 %d 终止\n", WTERMSIG(status));

        printf("【父进程】 我的 PID: %d, 我的父进程 PPID: %d\n", getpid(), getppid());
        printf("========== 父进程结束 ==========\n");
    }
    else {
        perror("fork 失败");
        return 1;
    }
    return 0;
}
