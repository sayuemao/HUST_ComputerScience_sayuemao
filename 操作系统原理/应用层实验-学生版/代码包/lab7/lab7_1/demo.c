#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/types.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>   /* major() / minor() */
#include <time.h>
#include <errno.h>

#define READ_SIZE 32

void show_device_info(const char *path) {
    struct stat st;
    if (stat(path, &st) == -1) { perror("stat"); return; }
    printf("\n=== %s ===\n", path);

    printf("  文件类型: ");
    if (S_ISCHR(st.st_mode))      printf("字符设备 (character special file)\n");
    else if (S_ISBLK(st.st_mode)) printf("块设备 (block special file)\n");
    else if (S_ISREG(st.st_mode)) printf("普通文件 (regular file)\n");
    else                          printf("其他\n");

    printf("  主次设备号: %d, %d\n", major(st.st_rdev), minor(st.st_rdev));
    printf("  权限: %o\n", st.st_mode & 0777);
    printf("  inode: %lu, 大小: %ld\n", (unsigned long)st.st_ino, (long)st.st_size);
}

void read_from_zero(void) {
    char buf[READ_SIZE];
    int fd = open("/dev/zero", O_RDONLY);
    if (fd < 0) { perror("open /dev/zero"); return; }

    ssize_t n = read(fd, buf, sizeof(buf));
    printf("\n=== 从 /dev/zero 读取 %zd 字节 ===\n", n);
    printf("  数据（前8字节）: ");
    for (int i = 0; i < 8 && i < n; i++) printf("%02x ", (unsigned char)buf[i]);
    printf("\n  （全 0 —— /dev/zero 无限返回 0 字节）\n");
    close(fd);
}

void write_to_null(void) {
    char buf[READ_SIZE];
    for (int i = 0; i < READ_SIZE; i++) buf[i] = 'A';

    int fd = open("/dev/null", O_WRONLY);
    if (fd < 0) { perror("open /dev/null"); return; }

    ssize_t n = write(fd, buf, sizeof(buf));
    printf("\n=== 向 /dev/null 写入 %zd 字节 ===\n", n);
    printf("  write 返回值 = %zd（声称写成功，实际全部丢弃）\n", n);
    close(fd);
}

void compare_random(void) {
    unsigned char buf[READ_SIZE];
    struct timespec t0, t1;
    int fd;
    ssize_t n;

    clock_gettime(CLOCK_MONOTONIC, &t0);
    fd = open("/dev/urandom", O_RDONLY);
    n  = read(fd, buf, sizeof(buf));
    clock_gettime(CLOCK_MONOTONIC, &t1);
    long ns1 = (t1.tv_sec - t0.tv_sec) * 1000000000L + (t1.tv_nsec - t0.tv_nsec);
    printf("\n=== 从 /dev/urandom 读取 %zd 字节 ===\n", n);
    printf("  耗时: %ld 纳秒\n", ns1);
    printf("  数据（前8字节）: ");
    for (int i = 0; i < 8 && i < n; i++) printf("%02x ", buf[i]);
    printf("\n");
    close(fd);

    clock_gettime(CLOCK_MONOTONIC, &t0);
    fd = open("/dev/random", O_RDONLY);
    n  = read(fd, buf, sizeof(buf));
    clock_gettime(CLOCK_MONOTONIC, &t1);
    long ns2 = (t1.tv_sec - t0.tv_sec) * 1000000000L + (t1.tv_nsec - t0.tv_nsec);
    printf("\n=== 从 /dev/random 读取 %zd 字节 ===\n", n);
    printf("  耗时: %ld 纳秒\n", ns2);
    printf("  数据（前8字节）: ");
    for (int i = 0; i < 8 && i < n; i++) printf("%02x ", buf[i]);
    printf("\n");
    close(fd);
}

int main(void) {
    printf("========================================\n");
    printf("  openEuler 字符设备观察实验\n");
    printf("========================================\n");

    show_device_info("/dev/zero");
    show_device_info("/dev/null");
    show_device_info("/dev/random");
    show_device_info("/dev/urandom");
    show_device_info("/dev/nvme0n1");     /* 块设备（名字看 lsblk） */
    show_device_info("/etc/hosts");       /* 普通文件做对照 */

    read_from_zero();
    write_to_null();
    compare_random();

    printf("\n========================================\n  实验完成\n========================================\n");
    return 0;
}
