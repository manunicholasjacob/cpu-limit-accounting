cd /home/manu/quota-law; S=llama.cpp; Q=/mnt/c/dev/quota-law/src
for V in omp pool; do B=build_x86_$V; g++ -O2 -std=c++17 -static -I$S/include -I$S/ggml/include $Q/qb.cpp -o qbn_x86_$V -Wl,--start-group $(find $B -name "*.a") -Wl,--end-group $([ $V = omp ] && echo -fopenmp) -lpthread -ldl -lm 2>&1 | grep -i " error" ; done
g++ -O2 -ffast-math -mavx2 -mfma -static -fopenmp $Q/fj.cpp -o qbn_x86_fj; ls -la qbn_*; ls /sys/bus/event_source/devices; cat /sys/devices/cpu*/type 2>/dev/null; cat /proc/sys/kernel/perf_event_paranoid
