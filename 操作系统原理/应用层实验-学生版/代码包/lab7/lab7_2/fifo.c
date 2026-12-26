#include <stdio.h>
#include <stdlib.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <string.h>
#include <sys/stat.h>

#define FIFO_NAME "/tmp/my_fifo"

int main(void) {
    int fd_block, fd_nonblock;
    char buf[128];
    ssize_t n;

    /* 1) 创建 FIFO */
    if (mkfifo(FIFO_NAME, 0666) == -1 && errno != EEXIST) {
        perror("mkfifo"); return 1;
    }
    printf("FIFO 已创建: %s\n", FIFO_NAME);

    /* 2) 非阻塞打开读端（没有写端也立刻返回） */
    fd_nonblock = open(FIFO_NAME, O_RDONLY | O_NONBLOCK);
    if (fd_nonblock < 0) { perror("open nonblock"); return 1; }
    printf("非阻塞 open 成功，fd=%d（没有写端也不阻塞）\n", fd_nonblock);

    /* 3) 非阻塞读：没有写端 → 返回 0（EOF），不是 EAGAIN */
    n = read(fd_nonblock, buf, sizeof(buf));
    if (n > 0)       printf("读到 %zd 字节\n", n);
    else if (n == 0) printf("read 返回 0：当前没有任何写端，视为 EOF\n");
    else             printf("read 返回 -1，errno=%d (%s)\n", errno, strerror(errno));
    close(fd_nonblock);

    /* 3b) 想看到 EAGAIN：让管道"有写端但没数据"——用 O_RDWR 自己持有写端 */
    printf("\n--- 追加观察：有写端但无数据 ---\n");
    int fd_rw = open(FIFO_NAME, O_RDWR | O_NONBLOCK);
    n = read(fd_rw, buf, sizeof(buf));
    if (n < 0)
        printf("read 返回 -1，errno=%d (%s) ← 这才是 EAGAIN\n", errno, strerror(errno));
    else
        printf("read 返回 %zd\n", n);
    close(fd_rw);

    /* 4) 阻塞打开读端：会挂起，直到另一个终端有写端打开 */
    printf("\n=== 阻塞 open ===\n");
    printf("现在会挂起，等写端。请在另一个终端执行：\n");
    printf("    echo 'hello from writer' > %s\n", FIFO_NAME);
    fflush(stdout);

    fd_block = open(FIFO_NAME, O_RDONLY);        /* ← 这里会停住 */
    printf("阻塞 open 返回了（说明有写端打开过）\n");

    n = read(fd_block, buf, sizeof(buf) - 1);
    if (n > 0) { buf[n] = '\0'; printf("阻塞 read 读到: %s", buf); }
    else       printf("read 返回 %zd\n", n);
    close(fd_block);

    unlink(FIFO_NAME);
    printf("\nFIFO 已删除\n");
    return 0;
}
