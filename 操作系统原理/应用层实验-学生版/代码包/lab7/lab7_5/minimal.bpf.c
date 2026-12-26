#include "vmlinux.h"
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_tracing.h>

char LICENSE[] SEC("license") = "GPL";

SEC("tp/syscalls/sys_enter_openat")
int trace_openat(struct trace_event_raw_sys_enter *ctx)
{
    const char *filename = (const char *)ctx->args[1];
    char comm[16];
    char path[128];

    bpf_get_current_comm(&comm, sizeof(comm));

    /* 关键修复：ctx->args[1] 是【用户空间指针】，bpf_printk 的 %s
       不能直接解引用它（openEuler 开启 SMAP，直接读会失败，
       FILE= 后面就是空的）。必须先用 helper 拷到内核栈上。 */
    bpf_probe_read_user_str(path, sizeof(path), filename);

    bpf_printk("openEuler-eBPF: PID=%d COMM=%s FILE=%s\n",
               bpf_get_current_pid_tgid() >> 32,
               comm,
               path);
    return 0;
}