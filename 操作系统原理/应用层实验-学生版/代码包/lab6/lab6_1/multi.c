/* 实验1-4: 多进程和多文件描述符访问同一文件时的偏移行为 */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>
#include <string.h>
#include <sys/wait.h>

#define FILENAME "shared.txt"

void print_offset(int fd, const char *label) {
    off_t off = lseek(fd, 0, SEEK_CUR);
    printf("        %s: fd=%d, 偏移量=%ld\n", label, fd, (long)off);
}

int main() {
    int fd1, fd2;
    pid_t pid;
    char buf[64];
    ssize_t n;

    printf("===== 实验4: 多进程/多文件描述符访问同一文件的偏移行为 =====\n\n");

    /* ============================================================
     * 场景1: 同一进程内，两次 open() 同一文件
     * 结果: 两个 fd 对应两个独立的打开文件表项，偏移量互相独立
     * ============================================================ */
    printf("[场景1] 同一进程内，两次 open() 同一文件\n");
    // TODO: 两个文件描述符指向同一个文件
    fd1 = open(FILENAME, O_RDWR | O_CREAT | O_TRUNC, 0644);
    fd2 = open(FILENAME, O_RDWR);
    printf("    fd1 = %d, fd2 = %d\n", fd1, fd2);

    printf("    向 fd1 写入: \"AAAAA\"\n");
    write(fd1, "AAAAA", 5);
    print_offset(fd1, "fd1 写入后");
    print_offset(fd2, "fd2 此时  ");

    printf("    向 fd2 写入: \"BBB\"\n");
    write(fd2, "BBB", 3);
    print_offset(fd1, "fd1 此时  ");
    print_offset(fd2, "fd2 写入后");

    lseek(fd1, 0, SEEK_SET);
    memset(buf, 0, sizeof(buf));
    n = read(fd1, buf, sizeof(buf)-1);
    printf("    用 fd1 从开头读取: \"%s\"\n", buf);

    close(fd1);
    close(fd2);

    /* ============================================================
     * 场景2: 两个进程各自独立 open() 同一文件
     * 结果: 两个进程有各自独立的打开文件表项，偏移量互相独立
     * ============================================================ */
    printf("\n[场景2] 两个进程各自独立 open() 同一文件\n");

    /* TODO：父进程先创建文件并写入初始内容 */
    fd1 = open(FILENAME, O_RDWR | O_CREAT | O_TRUNC, 0644);
    write(fd1, "0123456789", 10);
    lseek(fd1, 0, SEEK_SET);
    printf("    父进程创建文件并写入 \"0123456789\"\n");
    print_offset(fd1, "父进程 fd1");

    pid = fork();
    if (pid < 0) {
        perror("fork 失败");
        exit(EXIT_FAILURE);
    }

    if (pid == 0) {
        /* TODO：子进程: 独立重新 open 同一文件 */
        int fd_child = open(FILENAME, O_RDONLY);
        printf("\n    [子进程] 独立 open() 文件，fd=%d\n", fd_child);

        printf("    [子进程] lseek 到偏移5...\n");
        lseek(fd_child, 5, SEEK_SET);
        print_offset(fd_child, "子进程 lseek后");

        printf("    [子进程] 从偏移5读取3字节...\n");
        memset(buf, 0, sizeof(buf));
        read(fd_child, buf, 3);
        printf("    [子进程] 读到: \"%s\"\n", buf);
        print_offset(fd_child, "子进程读取后");

        close(fd_child);
        exit(0);

    } else {
        /* TODO：父进程: 等待子进程结束，观察自己的偏移量是否被影响 */
        wait(NULL);
        printf("\n    [父进程] 子进程已结束\n");
        print_offset(fd1, "父进程 fd1(子进程结束后)");

        printf("    [父进程] 从当前偏移继续读取3字节...\n");
        memset(buf, 0, sizeof(buf));
        read(fd1, buf, 3);
        printf("    [父进程] 读到: \"%s\"\n", buf);
        print_offset(fd1, "父进程读取后");

        close(fd1);
    }

    unlink(FILENAME);
    return 0;
}
