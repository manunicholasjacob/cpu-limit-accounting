#!/bin/bash
# build.sh <aarch64|x86> <omp|pool>
set -e
A=$1; V=$2; S=~/quota-law/llama.cpp; B=~/quota-law/build_${A}_$V
[ $V = omp ] && O=ON || O=OFF
X="-DGGML_NATIVE=OFF"
if [ $A = aarch64 ]; then X="$X -DCMAKE_SYSTEM_NAME=Linux -DCMAKE_SYSTEM_PROCESSOR=aarch64 -DCMAKE_C_COMPILER=aarch64-linux-gnu-gcc -DCMAKE_CXX_COMPILER=aarch64-linux-gnu-g++ -DGGML_CPU_ARM_ARCH=armv8.2-a+dotprod+fp16"
else X="$X -DGGML_AVX=ON -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON -DGGML_BMI2=ON"; fi
cmake -S $S -B $B -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF -DGGML_OPENMP=$O -DGGML_LLAMAFILE=ON -DLLAMA_BUILD_COMMON=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_TOOLS=OFF -DLLAMA_BUILD_SERVER=OFF -DLLAMA_CURL=OFF $X > $B.log 2>&1
nice ninja -j 6 -C $B llama >> $B.log 2>&1
[ $A = aarch64 ] && G=aarch64-linux-gnu-g++ || G=g++
$G -O2 -std=c++17 -static -I$S/include -I$S/ggml/include /mnt/c/dev/quota-law/src/qb.cpp -o ~/quota-law/qb_${A}_$V -Wl,--start-group $(find $B -name "*.a") -Wl,--end-group $([ $V = omp ] && echo -fopenmp) -lpthread -ldl -lm
ls -la ~/quota-law/qb_${A}_$V
