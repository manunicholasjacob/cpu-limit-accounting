// cycles, instructions and reference cycles of the whole process (threads included), user mode
#pragma once
#include <linux/perf_event.h>
#include <sys/syscall.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <cstring>
struct Pmu{ int fd[3]={-1,-1,-1};
  void open(){ const unsigned long long cf[3]={PERF_COUNT_HW_CPU_CYCLES,PERF_COUNT_HW_INSTRUCTIONS,PERF_COUNT_HW_REF_CPU_CYCLES};
    for(int i=0;i<3;i++){ perf_event_attr a; memset(&a,0,sizeof a); a.type=PERF_TYPE_HARDWARE; a.size=sizeof a; a.config=cf[i]; a.inherit=1; a.exclude_kernel=1; a.exclude_hv=1; fd[i]=(int)syscall(SYS_perf_event_open,&a,0,-1,-1,0); } }
  void read(double*v){ for(int i=0;i<3;i++){ long long x=0; v[i]=(fd[i]>=0&&::read(fd[i],&x,8)==8)?(double)x:-1; } }
};
