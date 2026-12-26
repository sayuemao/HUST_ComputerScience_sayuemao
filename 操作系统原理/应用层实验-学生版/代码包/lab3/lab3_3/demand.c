#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define PAGE_SIZE 4096           // Linux 典型页面大小 4KB
#define NUM_PAGES (512 * 256)    // 申请 512MB: 512 * 256 * 4KB = 512MB
// 如内存不足，可改为 128MB: #define NUM_PAGES (128 * 256)

int main() {
    char *memory;
    size_t total_size = (size_t)NUM_PAGES * PAGE_SIZE;

    printf("=== 按需调页实验 ===\n");
    printf("页面大小: %d bytes\n", PAGE_SIZE);
    printf("申请页面数: %d\n", NUM_PAGES);
    printf("总申请内存: %zu MB\n", total_size / (1024 * 1024));
    printf("进程PID: %d\n", getpid());
    printf("\n按回车键开始申请内存（仅分配虚拟地址空间）...\n");
    getchar();

    // 1. 申请内存，但暂不访问（只分配虚拟内存，不分配物理页框）
    memory = (char *)malloc(total_size);
    if (!memory) {
        perror("malloc failed");
        return 1;
    }
    printf("malloc 完成: 已分配虚拟地址空间，尚未访问物理内存\n");
    printf("按回车键开始第1阶段访问（访问前1/4页面）...\n");
    getchar();

    // 2. 阶段1：访问前 1/4 页面
    for (int i = 0; i < NUM_PAGES / 4; i++) {
        memory[i * PAGE_SIZE] = 'A';  // 每个页面写一个字节
    }
    printf("阶段1完成: 已访问 %d 个页面\n", NUM_PAGES / 4);
    printf("按回车键开始第2阶段访问（访问接下来1/4页面）...\n");
    getchar();

    // 3. 阶段2：访问接下来 1/4 页面
    for (int i = NUM_PAGES / 4; i < NUM_PAGES / 2; i++) {
        memory[i * PAGE_SIZE] = 'B';
    }
    printf("阶段2完成: 已累计访问 %d 个页面\n", NUM_PAGES / 2);
    printf("按回车键开始第3阶段访问（访问全部页面）...\n");
    getchar();

    // 4. 阶段3：访问全部页面
    for (int i = NUM_PAGES / 2; i < NUM_PAGES; i++) {
        memory[i * PAGE_SIZE] = 'C';
    }
    printf("阶段3完成: 已访问全部 %d 个页面\n", NUM_PAGES);
    printf("\n实验结束。按回车键退出...\n");
    getchar();

    free(memory);
    return 0;
}