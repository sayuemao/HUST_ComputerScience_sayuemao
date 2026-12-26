#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

int main() {
    printf("PID: %d\n", getpid());
    void *p1 = malloc(1024);
    printf("p1 = %p\n", p1);
    getchar();

    void *p2 = malloc(256 * 1024);
    printf("p2 = %p\n", p2);
    getchar();

    void *p3 = malloc(1024 * 1024);
    printf("p3 = %p\n", p3);
    getchar();

    free(p1);
    free(p2);
    free(p3);
    getchar();

    return 0;
}