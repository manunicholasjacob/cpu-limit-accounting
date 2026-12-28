// fj: fork-join loop with a barrier after every step. Same cell protocol as qb; the mode field picks the work:
//  c<us>      compute only, total work split evenly, <us> microseconds per step on one thread
//  i<us>      as c, but thread 0 gets twice the share of the others
//  n<us>      as c, but with no barrier at all: every thread loops on its own share
//  t<MiB>     memory triad over arrays of <MiB> MiB in total
#include <omp.h>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <string>
#include <vector>
#include <fstream>
#include <iostream>
#include <sstream>
#include "pmu.h"
static double now(){ timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return t.tv_sec+t.tv_nsec*1e-9; }
static std::string CG;
static bool put(const std::string&p,const std::string&v){ std::ofstream f(p); f<<v; f.flush(); return f.good(); }
struct St{ long long usage=0,per=0,thr=0,thrus=0; };
static St stat_(){ St s; std::ifstream f(CG+"/cpu.stat"); std::string k; long long v; while(f>>k>>v){ if(k=="usage_usec")s.usage=v; else if(k=="nr_periods")s.per=v; else if(k=="nr_throttled")s.thr=v; else if(k=="throttled_usec")s.thrus=v;} return s; }
static double spin(long n){ double x=1.0; for(long i=0;i<n;i++) x=x*1.0000001+1e-9; return x; }
int main(int argc,char**argv){
  Pmu pm; pm.open(); double ha[3],hz[3]; CG=argv[2]; double t=now(); volatile double sink=spin(50000000); double per_us=50000000/((now()-t)*1e6); (void)sink;
  std::vector<float> a,b,c; std::string line; setvbuf(stdout,nullptr,_IOLBF,0);
  while(std::getline(std::cin,line)){
    std::istringstream is(line); std::string id,q,mode; int T; long P,b_,s; double secs; if(!(is>>id>>T>>q>>P>>b_>>s>>mode>>secs))continue;
    bool ok=put(CG+"/cpu.max.burst","0"); ok&=put(CG+"/cpu.max",q+" "+std::to_string(P)); if(b_)ok&=put(CG+"/cpu.max.burst",std::to_string(b_)); ok&=put("/proc/sys/kernel/sched_cfs_bandwidth_slice_us",std::to_string(s)); if(!ok){printf("{\"id\":\"%s\",\"err\":\"set\"}\n",id.c_str());continue;}
    const char k=mode[0]; const long arg=atol(mode.c_str()+1); long n=0;
    if(k=='t'){ n=arg*1048576/12; if((long)a.size()!=n){ a.assign(n,1);b.assign(n,2);c.assign(n,3);} }
    double w=0,wall=0; long steps=0; St A,Z; bool go=true; int phase=0; double t0=now();
    #pragma omp parallel num_threads(T)
    { const int me=omp_get_thread_num(); const double tot=arg*per_us; long mine= k=='i' ? (long)(tot*(me==0&&T>1?2.0:1.0)/(T>1?T+1:1)) : (long)(tot/T); double z=0;
      if(k=='n'){ // control: same work, no waiting on other threads
        long my=0; bool in=false; double x; while((x=now())-t0<0.4) z+=spin(mine);
        #pragma omp barrier
        #pragma omp master
        { A=stat_(); pm.read(ha); w=now(); }
        #pragma omp barrier
        in=true; while(now()-w<secs){ z+=spin(mine); my++; } (void)in;
        #pragma omp critical
        steps+=my;
        #pragma omp barrier
        #pragma omp master
        { wall=now()-w; Z=stat_(); pm.read(hz); }
      } else while(go){
        if(k=='t'){ long lo=n*me/T,hi=n*(me+1)/T; float*x=a.data();const float*y=b.data(),*u=c.data(); for(long i=lo;i<hi;i++)x[i]=y[i]+1.5f*u[i]; } else z+=spin(mine);
        #pragma omp barrier
        #pragma omp master
        { double x=now(); if(phase==0){ if(x-t0>0.4){ phase=1; A=stat_(); pm.read(ha); w=now(); steps=0; } } else { steps++; if(x-w>=secs){ wall=now()-w; Z=stat_(); pm.read(hz); go=false; } } }
        #pragma omp barrier
      }
      if(z==12345.678)puts("");
    }
    printf("{\"id\":\"%s\",\"T\":%d,\"quota\":\"%s\",\"period\":%ld,\"burst\":%ld,\"slice\":%ld,\"mode\":\"%s\",\"n\":%ld,\"wall\":%.6f,\"usage\":%.6f,\"periods\":%lld,\"throttled\":%lld,\"throttled_s\":%.6f,\"cyc\":%.0f,\"ins\":%.0f,\"ref\":%.0f,\"lat\":[0]}\n",id.c_str(),T,q.c_str(),P,b_,s,mode.c_str(),k=='n'?steps/T:steps,wall,(Z.usage-A.usage)*1e-6,Z.per-A.per,Z.thr-A.thr,(Z.thrus-A.thrus)*1e-6,hz[0]-ha[0],hz[1]-ha[1],hz[2]-ha[2]);
  }
  put(CG+"/cpu.max.burst","0"); put(CG+"/cpu.max","max 100000"); put("/proc/sys/kernel/sched_cfs_bandwidth_slice_us","5000"); return 0;
}
