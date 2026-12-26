/* 实验1-2: lseek 文件偏移演示 */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>
#include <string.h>

#define FILENAME "lseek_test.txt"

void print_offset(int fd, const char *label) {
    off_t off = lseek(fd, 0, SEEK_CUR);
    printf("    %s: 当前偏移量 = %ld\n", label, (long)off);
}

int main() {
    int fd;
    ssize_t n;
    char buf[64];
    off_t bad_off, hole_off;
    const char *msg1 = "ABCDEFGHIJ";
    const char *msg2 = "12345";
    const char *msg3 = "XYZ";

    printf("===== 实验2: lseek 文件偏移变化演示 =====\n\n");

    /* 创建并写入初始数据 */
    fd = open(FILENAME, O_RDWR | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) {
        perror("open 失败");
        exit(EXIT_FAILURE);
    }
    printf("[1] 打开文件 %s，写入初始数据: \"%s\"\n", FILENAME, msg1);
    write(fd, msg1, strlen(msg1));
    print_offset(fd, "写入后");
    printf("    文件大小: %ld 字节\n", (long)lseek(fd, 0, SEEK_END));

    /* TODO: lseek 到文件开头 */
    lseek(fd, 0, SEEK_SET);
    print_offset(fd, "跳转后");
    memset(buf, 0, sizeof(buf));
    n = read(fd, buf, 3);
    printf("    从开头读取 %zd 字节: \"%s\"\n", n, buf);
    print_offset(fd, "读取后");

    /* TODO: lseek 到文件末尾 */
    lseek(fd, 0, SEEK_END);
    print_offset(fd, "跳转后");
    printf("    在末尾追加写入: \"%s\"\n", msg2);
    write(fd, msg2, strlen(msg2));
    print_offset(fd, "追加后");

    /* TODO: 查看当前文件内容 */
    lseek(fd, 0, SEEK_SET);
    memset(buf, 0, sizeof(buf));
    n = read(fd, buf, sizeof(buf) - 1);
    printf("    当前文件内容: \"%s\"\n", buf);

    /* TODO: lseek 到指定位置并覆盖写入 */
    lseek(fd, 3, SEEK_SET);
    print_offset(fd, "跳转后");
    printf("    从偏移量3覆盖写入: \"%s\"\n", msg3);
    write(fd, msg3, strlen(msg3));
    print_offset(fd, "覆盖后");

    /* TODO: 查看最终文件内容 */
    lseek(fd, 0, SEEK_SET);
    memset(buf, 0, sizeof(buf));
    n = read(fd, buf, sizeof(buf) - 1);
    printf("    最终文件内容: \"%s\"\n", buf);

    /* TODO: lseek 到负数偏移（非法） */
    bad_off = lseek(fd, -5, SEEK_SET);
    if (bad_off == (off_t)-1) {
        perror("    lseek 失败（预期行为）");
    }

    /* TODO: lseek 超出文件末尾 */
    hole_off = lseek(fd, 20, SEEK_SET);
    printf("    lseek 返回值 = %ld\n", (long)hole_off);
    printf("    写入一个字节 '!' 形成文件空洞\n");
    write(fd, "!", 1);
    printf("    文件大小: %ld 字节 (注意: 中间有空洞)\n", (long)lseek(fd, 0, SEEK_END));

    close(fd);
    unlink(FILENAME);
    printf("\n文件 %s 已清理\n", FILENAME);
    return 0;
}
