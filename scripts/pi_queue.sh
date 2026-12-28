#!/bin/bash
# Full Pi campaign, one job at a time. Run as root from ~/ql.
cd /home/manu/ql; while [ ! -f pilot2.done ]; do sleep 5; done; mkdir -p full; M=/home/manu/models; O=/home/manu/memwall/models
Q=$M/qwen2.5-0.5b-instruct
job(){ # name set blocks seed modes binary model barrier poll
  [ -f full/$1.done ] && return; rm -f full/$1.jsonl full/$1.jsonl.err
  python3 cells.py $2 $3 $4 4 full/$1.txt $5; bash run_qb.sh "$6" "$7" full/$1.txt full/$1.jsonl $8 $9 && touch full/$1.done; }
B=./qb_aarch64_omp; N=./qb_aarch64_pool
job grid_q4km grid 10 11 d $B $Q-q4_k_m.gguf omp
job grid_q40 grid 10 12 d $B $Q-q4_0.gguf omp
job tune_q4km tune 8 13 d $B $Q-q4_k_m.gguf omp
job grid_llama1b grid 8 14 d $B $M/llama-3.2-1b-instruct-q4_0.gguf omp
job burst_q4km burst 8 15 d $B $Q-q4_k_m.gguf omp
job pool50_q4km small 8 16 d $N $Q-q4_k_m.gguf pool 50
job pool0_q4km small 8 17 d $N $Q-q4_k_m.gguf pool 0
export GOMP_SPINCOUNT=0; job gomp0_q4km small 8 18 d $B $Q-q4_k_m.gguf omp; unset GOMP_SPINCOUNT
export OMP_WAIT_POLICY=active; job active_q4km small 8 19 d $B $Q-q4_k_m.gguf omp; unset OMP_WAIT_POLICY
job fj small 6 20 n2000,c100,c2000,i2000,t64 ./qb_fj_aarch64 none omp
export GOMP_SPINCOUNT=0; job fj_gomp0 small 6 21 n2000,c100,c2000,i2000,t64 ./qb_fj_aarch64 none omp; unset GOMP_SPINCOUNT
F=$O/mobilenetv2-12.onnx,$O/resnet50-v1-7.onnx
job ort_spin small 6 22 m0,m1 ./ort_spin.sh $F omp
job ort_nospin small 6 23 m0,m1 ./ort_nospin.sh $F omp
job prefill_q4km prefill 4 24 p $B $Q-q4_k_m.gguf omp
job grid_q80 grid 6 25 d $B $Q-q8_0.gguf omp
job grid_15b grid 6 26 d $B $M/qwen2.5-1.5b-instruct-q4_0.gguf omp
touch full/ALL.done
