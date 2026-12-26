/* 实验1-3: 顺序写入、覆盖写入和追加写入对比 */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>
#include <string.h>

#define FILENAME_SEQ   "test_seq.txt"
#define FILENAME_OVER  "test_over.txt"
#define FILENAME_APPEND "test_append.txt"

void show_file(const char *name) {
    int fd = open(name, O_RDONLY);
    if (fd < 0) return;
    char buf[128];
    memset(buf, 0, sizeof(buf));
    ssize_t n = read(fd, buf, sizeof(buf)-1);
    printf("    文件内容 (长度=%zd): \"%s\"\n", n, buf);
    close(fd);
}

int main() {
    int fd;
    const char *init = "ABCDE";
    const char *w1 = "123";
    const char *w2 = "XY";

    printf("===== 实验3: 顺序写入 vs 覆盖写入 vs 追加写入 =====\n\n");

    /* ---- 3.1 顺序写入 ---- */
    printf("[1] 顺序写入演示 (O_RDWR | O_TRUNC)\n");
    fd = open(FILENAME_SEQ, O_RDWR | O_CREAT | O_TRUNC, 0644);
    // TODO: 顺序写入 init, w1, w2
    write(fd, init, strlen(init));
    write(fd, w1, strlen(w1));
    write(fd, w2, strlen(w2));
    show_file(FILENAME_SEQ);
    close(fd);

    /* ---- 3.2 覆盖写入 ---- */
    printf("[2] 覆盖写入演示 (O_RDWR, lseek到开头后写入)\n");
    fd = open(FILENAME_OVER, O_RDWR | O_CREAT | O_TRUNC, 0644);
    // TODO: 覆盖写入 init, w1, w2
    write(fd, init, strlen(init));
    lseek(fd, 0, SEEK_SET);
    write(fd, w1, strlen(w1));       /* 覆盖 ABC→123DE */
    lseek(fd, 0, SEEK_SET);
    write(fd, w2, strlen(w2));       /* 覆盖 XY3DE */
    show_file(FILENAME_OVER);
    close(fd);

    /* ---- 3.3 追加写入 ---- */
    printf("[3] 追加写入演示 (O_APPEND)\n");
    fd = open(FILENAME_APPEND, O_WRONLY | O_CREAT | O_TRUNC | O_APPEND, 0644);
    // TODO: 追加写入 init, w1, w2
    write(fd, init, strlen(init));
    write(fd, w1, strlen(w1));
    write(fd, w2, strlen(w2));
    show_file(FILENAME_APPEND);
    close(fd);

    unlink(FILENAME_SEQ);
    unlink(FILENAME_OVER);
    unlink(FILENAME_APPEND);
    printf("实验文件已清理\n");
    return 0;
}
