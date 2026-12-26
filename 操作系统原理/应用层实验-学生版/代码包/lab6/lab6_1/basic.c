/* 实验1-1: 基本的 open/read/write/close 操作 */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>
#include <string.h>

#define FILENAME "testfile.txt"
#define BUFFER_SIZE 256

int main() {
    int fd;
    ssize_t n;
    char buf[BUFFER_SIZE];
    const char *msg = "Hello, openEuler!\n这是使用POSIX文件接口写入的内容。\n";

    printf("===== 实验1: 基本的 open/read/write/close 操作 =====\n\n");

    /* 1) TODO: 使用 open() 创建/打开文件 */
    printf("[1] 使用 open() 创建文件: %s\n", FILENAME);
    fd = open(FILENAME, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) { perror("open"); return 1; }
    printf("    文件描述符 fd = %d\n", fd);

    /* 2) TODO: 使用 write() 写入数据 */
    printf("[2] 使用 write() 写入数据...\n");
    n = write(fd, msg, strlen(msg));
    printf("    成功写入 %zd 字节\n", n);

    /* 3) TODO: 使用 close() 关闭文件 */
    printf("[3] 使用 close() 关闭文件描述符 %d\n", fd);
    close(fd);
    printf("    文件已关闭\n");

    /* 4) TODO: 重新以只读方式打开文件 */
    printf("[4] 使用 open() 以只读方式打开: %s\n", FILENAME);
    fd = open(FILENAME, O_RDONLY);
    if (fd < 0) { perror("open"); return 1; }
    printf("    文件描述符 fd = %d\n", fd);

    /* 5) TODO: 使用 read() 读取数据 */
    printf("[5] 使用 read() 读取数据...\n");
    memset(buf, 0, sizeof(buf));
    n = read(fd, buf, sizeof(buf) - 1);
    printf("    成功读取 %zd 字节\n", n);
    printf("    内容:\n---\n%s---\n", buf);

    /* 6) TODO: 关闭文件 */
    printf("[6] 使用 close() 关闭文件描述符 %d\n", fd);
    close(fd);

    /* 清理 */
    unlink(FILENAME);
    printf("\n文件 %s 已清理\n", FILENAME);
    return 0;
}
