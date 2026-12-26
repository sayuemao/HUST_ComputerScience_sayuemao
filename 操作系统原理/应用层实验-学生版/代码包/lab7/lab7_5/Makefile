# SPDX-License-Identifier: (LGPL-2.1 OR BSD-2-Clause)
CLANG ?= clang
LLVM_STRIP ?= llvm-strip
BPFTOOL ?= bpftool

ARCH := $(shell uname -m | sed 's/x86_64/x86/' | sed 's/aarch64/arm64/')

INCLUDES := -I. -I/usr/include/bpf -I/usr/include/$(ARCH)-linux-gnu -I/usr/include
CFLAGS := -g -Wall
ALL_LDFLAGS := $(LDFLAGS) -lbpf -lelf -lz

APPS = minimal

.PHONY: all clean vmlinux
all: vmlinux $(APPS)

# Generate vmlinux.h if not exists
vmlinux:
	@test -f vmlinux.h || (echo "Generating vmlinux.h from kernel BTF..." && \
		$(BPFTOOL) btf dump file /sys/kernel/btf/vmlinux format c > vmlinux.h)

# Generate BPF skeletons
%.skel.h: %.bpf.o
	$(BPFTOOL) gen skeleton $< > $@

# Build BPF code
%.bpf.o: %.bpf.c vmlinux.h
	$(CLANG) -g -O2 -target bpf -D__TARGET_ARCH_$(ARCH) \
		$(INCLUDES) -c $< -o $@
	$(LLVM_STRIP) -g $@

# Build user-space code
$(APPS): %: %.c %.skel.h
	$(CLANG) $(CFLAGS) $(INCLUDES) -o $@ $< $(ALL_LDFLAGS)

clean:
	rm -f $(APPS) *.o *.skel.h
