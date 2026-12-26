#include <stdio.h>
#include <unistd.h>

#define LOCAL_ARRAY_SIZE (1024 * 1024)

void recursive_func(int depth) {
    char local_array[LOCAL_ARRAY_SIZE];
    for (int i = 0; i < LOCAL_ARRAY_SIZE; i += 4096) {
        local_array[i] = (char)(depth & 0xFF);
    }
    printf("递归深度: %d, 局部数组地址: %p, 已用栈空间约: %d MB\n",
           depth, (void *)local_array, depth);
    fflush(stdout);
    recursive_func(depth + 1);
}

int main() {
    printf("进程PID: %d\n", getpid());
    printf("当前栈限制: ");
    fflush(stdout);
    system("ulimit -s");
    printf("\n按回车键开始递归（观察栈增长直到溢出）...\n");
    getchar();

    recursive_func(1);

    return 0;  // 永远不会执行到这里
}