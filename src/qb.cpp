// qb: decode/prefill speed and CPU time of llama.cpp under CFS bandwidth control.
// One process; the settings of its own cgroup (cgroup v2) change between cells.
// Cells come from stdin: id T quota_us|max period_us burst_us slice_us mode(d|p|m) seconds
#include "llama.h"
#include "ggml-cpu.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <string>
#include <vector>
#include <fstream>
#include <iostream>
#include <sstream>
#include <unistd.h>
#include "pmu.h"
#include <sys/resource.h>
#include <sys/mman.h>
static long majf(){ rusage r; getrusage(RUSAGE_SELF,&r); return r.ru_majflt; }
static double now(){ timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return t.tv_sec+t.tv_nsec*1e-9; }
static double cpu(){ timespec t; clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t); return t.tv_sec+t.tv_nsec*1e-9; }
static std::string CG;
static bool put(const std::string&p,const std::string&v){ std::ofstream f(p); f<<v; f.flush(); return f.good(); }
struct St{ long long usage=0,per=0,thr=0,thrus=0,nb=0,bus=0; };
static St stat_(){ St s; std::ifstream f(CG+"/cpu.stat"); std::string k; long long v; while(f>>k>>v){ if(k=="usage_usec")s.usage=v; else if(k=="nr_periods")s.per=v; else if(k=="nr_throttled")s.thr=v; else if(k=="throttled_usec")s.thrus=v; else if(k=="nr_bursts")s.nb=v; else if(k=="burst_usec")s.bus=v;} return s; }
static long rd(const char*p){ std::ifstream f(p); long v=-1; f>>v; return v; }
int main(int argc,char**argv){
  const char*model=argv[1]; CG=argc>2?argv[2]:""; const bool tp=argc>3&&!strcmp(argv[3],"pool"); const int poll=argc>4?atoi(argv[4]):50;
  llama_log_set([](ggml_log_level,const char*,void*){},nullptr);
  Pmu pm; pm.open(); double ha[3],hz[3]; llama_backend_init();
  auto mp=llama_model_default_params(); mp.n_gpu_layers=0;
  llama_model*m=llama_model_load_from_file(model,mp); if(!m){fprintf(stderr,"load failed\n");return 1;}
  auto cp=llama_context_default_params(); cp.n_ctx=512; cp.n_batch=128; cp.n_ubatch=128; cp.n_threads=1; cp.n_threads_batch=1;
  llama_context*c=llama_init_from_model(m,cp); if(!c)return 2;
  const int nv=llama_vocab_n_tokens(llama_model_get_vocab(m));
  auto*mem=llama_get_memory(c); ggml_threadpool*pool=nullptr; int poolT=0; int pos=0; unsigned rs=1;
  auto rnd=[&]{ rs=rs*1103515245u+12345u; return (llama_token)((rs>>8)%nv); };
  auto dec=[&]{ if(pos>=64){ llama_memory_clear(mem,true); pos=0; } llama_token t=rnd(); if(llama_decode(c,llama_batch_get_one(&t,1))){fprintf(stderr,"dec\n");exit(3);} llama_synchronize(c); pos++; };
  std::vector<llama_token> pr(128);
  auto pre=[&]{ llama_memory_clear(mem,true); pos=0; for(auto&t:pr)t=rnd(); if(llama_decode(c,llama_batch_get_one(pr.data(),128))){fprintf(stderr,"pre\n");exit(3);} llama_synchronize(c); llama_memory_clear(mem,true); };
  for(int i=0;i<4;i++)dec();
  fprintf(stderr,"mlockall %d\n",mlockall(MCL_CURRENT));
  std::string line; setvbuf(stdout,nullptr,_IOLBF,0);
  while(std::getline(std::cin,line)){
    std::istringstream is(line); std::string id,q,mode; int T; long P,b,s; double secs;
    if(!(is>>id>>T>>q>>P>>b>>s>>mode>>secs))continue;
    if(!CG.empty()){ bool ok=put(CG+"/cpu.max.burst","0"); ok&=put(CG+"/cpu.max",q+" "+std::to_string(P)); if(b)ok&=put(CG+"/cpu.max.burst",std::to_string(b)); ok&=put("/proc/sys/kernel/sched_cfs_bandwidth_slice_us",std::to_string(s)); if(!ok){printf("{\"id\":\"%s\",\"err\":\"set\"}\n",id.c_str());continue;} }
    if(tp&&poolT!=T){ auto p=ggml_threadpool_params_default(T); p.poll=poll; auto*np=ggml_threadpool_new(&p); llama_attach_threadpool(c,np,np); if(pool)ggml_threadpool_free(pool); pool=np; poolT=T; }
    llama_set_n_threads(c,T,T);
    double w=now(); int k=0; do{ mode=="p"?pre():dec(); k++; }while(now()-w<0.4||k<2);
    St a=stat_(); pm.read(ha); long f0=majf(); double c0=cpu(),t0=now(),t1=t0; std::vector<double> lat; 
    do{ mode=="p"?pre():dec(); double t=now(); lat.push_back((t-t1)*1e3); t1=t; }while(t1-t0<secs||(int)lat.size()<(mode=="p"?2:12));
    double c1=cpu(); St z=stat_(); pm.read(hz); long f1=majf();
    printf("{\"id\":\"%s\",\"T\":%d,\"quota\":\"%s\",\"period\":%ld,\"burst\":%ld,\"slice\":%ld,\"mode\":\"%s\",\"n\":%zu,\"wall\":%.6f,\"cpu\":%.6f,\"usage\":%.6f,\"periods\":%lld,\"throttled\":%lld,\"throttled_s\":%.6f,\"bursts\":%lld,\"temp\":%ld,\"khz\":%ld,\"cyc\":%.0f,\"ins\":%.0f,\"ref\":%.0f,\"majflt\":%ld,\"lat\":[",id.c_str(),T,q.c_str(),P,b,s,mode.c_str(),lat.size()*(mode=="p"?128:1),t1-t0,c1-c0,(z.usage-a.usage)*1e-6,z.per-a.per,z.thr-a.thr,(z.thrus-a.thrus)*1e-6,z.nb-a.nb,rd("/sys/class/thermal/thermal_zone0/temp"),rd("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq"),hz[0]-ha[0],hz[1]-ha[1],hz[2]-ha[2],f1-f0);
    for(size_t i=0;i<lat.size();i++)printf("%s%.3f",i?",":"",lat[i]); printf("]}\n");
  }
  if(!CG.empty()){ put(CG+"/cpu.max.burst","0"); put(CG+"/cpu.max","max 100000"); put("/proc/sys/kernel/sched_cfs_bandwidth_slice_us","5000"); }
  return 0;
}
