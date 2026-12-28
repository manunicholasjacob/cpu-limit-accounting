// duty: no CPU limit at all. T independent threads work for on_ms, then all sleep until the next multiple of period_ms.
// Shows whether pauses alone make the same work cost more CPU time. usage: duty <reps> <seed>; modes: cont, duty
#include <atomic>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <random>
#include <thread>
#include <vector>
static double now(clockid_t c=CLOCK_MONOTONIC){ timespec t; clock_gettime(c,&t); return t.tv_sec+t.tv_nsec*1e-9; }
static double spin(long n){ double x=1.0; for(long i=0;i<n;i++) x=x*1.0000001+1e-9; return x; }
struct C{ int T; double on,per; };
int main(int a,char**v){ int reps=atoi(v[1]); std::mt19937 r(atoi(v[2])); std::vector<C> L; volatile double sink=0;
  for(int T:{1,2,3,4,6,8}){ L.push_back({T,0,0}); for(double f:{0.17,0.25,0.5,0.75}) L.push_back({T,.1*f,.1}); L.push_back({T,.005,.01}); L.push_back({T,.25,.5}); }
  for(int k=0;k<reps;k++){ std::shuffle(L.begin(),L.end(),r);
    for(auto&c:L){ std::vector<double> cpu(c.T); std::vector<long> n(c.T); double t0=now()+.02, end=t0+2.4; std::vector<std::thread> th;
      for(int i=0;i<c.T;i++) th.emplace_back([&,i]{ timespec s; auto until=[&](double x){ s.tv_sec=(time_t)x; s.tv_nsec=(long)((x-s.tv_sec)*1e9); clock_nanosleep(CLOCK_MONOTONIC,TIMER_ABSTIME,&s,nullptr); };
        until(t0); double z=0,c0=0; long m=0; bool in=false; for(long p=0;;p++){ double b=t0+p*c.per; if(c.per&&b>=end)break; if(c.per)until(b);
          if(!in&&now()>=t0+.4){ in=true; c0=now(CLOCK_THREAD_CPUTIME_ID); m=0; }
          while(c.per? now()<b+c.on : now()<end){ z+=spin(20000); m++; if(!in&&!c.per&&now()>=t0+.4){ in=true; c0=now(CLOCK_THREAD_CPUTIME_ID); m=0; } }
          if(!c.per)break; }
        cpu[i]=now(CLOCK_THREAD_CPUTIME_ID)-c0; n[i]=m; if(z==1.234)sink=z; });
      for(auto&t:th)t.join(); double u=0; long m=0; for(int i=0;i<c.T;i++){ u+=cpu[i]; m+=n[i]; }
      printf("{\"rep\":%d,\"T\":%d,\"on_ms\":%.1f,\"period_ms\":%.0f,\"us_per_step\":%.3f}\n",k,c.T,c.on*1e3,c.per*1e3,u/m*1e6); fflush(stdout); } } }
