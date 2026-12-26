#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <sys/select.h>
#include <sys/stat.h>
#include <sys/types.h>

#define FIFO_NAME "/tmp/my_select_fifo"
#define BUF_SIZE 256

int main(void) {
    int fd_fifo;
    fd_set read_fds;
    int max_fd;
    char buf[BUF_SIZE];
    int running = 1;
    int ret;

    printf("=== select() 多路复用实验 ===\n\n");

    if (mkfifo(FIFO_NAME, 0666) == -1 && errno != EEXIST) {
        perror("mkfifo"); return 1;
    }
    printf("FIFO 已就绪: %s\n", FIFO_NAME);

    fd_fifo = open(FIFO_NAME, O_RDONLY | O_NONBLOCK);
    if (fd_fifo < 0) { perror("open fifo"); return 1; }
    printf("FIFO 打开成功 (fd=%d)，stdin fd=0\n", fd_fifo);
    printf("\n使用说明:\n");
    printf("  - 在键盘输入文字 -> 通过标准输入读取\n");
    printf("  - 在另一个终端执行: echo 'xxx' > %s\n", FIFO_NAME);
    printf("  - 输入 'quit' 或按 Ctrl+D 退出\n\n");

    max_fd = (fd_fifo > STDIN_FILENO) ? fd_fifo : STDIN_FILENO;

    while (running) {
        FD_ZERO(&read_fds);                    /* 必须每轮重置！ */
        FD_SET(STDIN_FILENO, &read_fds);
        FD_SET(fd_fifo, &read_fds);

        printf("[select 等待中...]\n");
        ret = select(max_fd + 1, &read_fds, NULL, NULL, NULL);   /* 阻塞在这里 */
        if (ret == -1) { perror("select 错误"); break; }

        printf("[select 返回，有 %d 个fd就绪]\n", ret);

        if (FD_ISSET(STDIN_FILENO, &read_fds)) {
            memset(buf, 0, BUF_SIZE);
            ssize_t n = read(STDIN_FILENO, buf, BUF_SIZE - 1);
            if (n > 0) {
                if (buf[n-1] == '\n') buf[n-1] = '\0';
                printf("  [stdin] 读到: %s\n", buf);
                if (strcmp(buf, "quit") == 0) running = 0;
            } else if (n == 0) {
                printf("  [stdin] EOF，退出\n"); running = 0;
            }
        }

        if (FD_ISSET(fd_fifo, &read_fds)) {
            memset(buf, 0, BUF_SIZE);
            ssize_t n = read(fd_fifo, buf, BUF_SIZE - 1);
            if (n > 0) {
                if (buf[n-1] == '\n') buf[n-1] = '\0';
                printf("  [FIFO]  读到: %s\n", buf);
            } else if (n == 0) {
                printf("  [FIFO] 写端关闭，重新等待...\n");
                close(fd_fifo);
                fd_fifo = open(FIFO_NAME, O_RDONLY | O_NONBLOCK);
                if (fd_fifo > max_fd) max_fd = fd_fifo;
            } else if (errno != EAGAIN) {
                perror("read FIFO 错误");
            }
        }
    }

    close(fd_fifo);
    unlink(FIFO_NAME);
    printf("\n程序正常退出\n");
    return 0;
}
