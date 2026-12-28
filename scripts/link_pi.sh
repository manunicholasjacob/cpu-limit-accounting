cd /home/manu/quota-law; S=llama.cpp; Q=/mnt/c/dev/quota-law/src; X=aarch64-linux-gnu-g++
for V in omp pool; do B=build_aarch64_$V; $X -O2 -std=c++17 -static -I$S/include -I$S/ggml/include $Q/qb.cpp -o /mnt/c/dev/quota-law/data/qb_aarch64_$V -Wl,--start-group $(find $B -name "*.a") -Wl,--end-group $([ $V = omp ] && echo -fopenmp) -lpthread -ldl -lm 2>&1 | grep -i "error:"; done
$X -O2 -ffast-math -march=armv8.2-a -static -fopenmp $Q/fj.cpp -o /mnt/c/dev/quota-law/data/qb_fj_aarch64
