#!/bin/bash
# pi_paired.sh (root, in ~/ql): five variants of the same test, back to back in random order, ten rounds; then the pair and spin sets
cd /home/manu/ql; M=/home/manu/models/qwen2.5-0.5b-instruct; B=./qb_aarch64_omp; O=full
one() { # <variant> <cells> <out>
  case $1 in
    default) bash run_qb.sh $B $M-q4_k_m.gguf $2 $3;;
    sleep) GOMP_SPINCOUNT=0 bash run_qb.sh $B $M-q4_k_m.gguf $2 $3;;
    forever) GOMP_SPINCOUNT=infinite bash run_qb.sh $B $M-q4_k_m.gguf $2 $3;;
    active) OMP_WAIT_POLICY=active bash run_qb.sh $B $M-q4_k_m.gguf $2 $3;;
    q40) bash run_qb.sh $B $M-q4_0.gguf $2 $3;;
  esac; }
for r in $(seq 1 10); do for v in $(printf '%s\n' default sleep forever active q40 | shuf --random-source=<(yes $r)); do
  python3 cells.py small 1 7$r$( [ $v = q40 ] && echo 0 || echo 1 ) 4 c.txt; one $v c.txt $O/paired_$v.jsonl; done; done
for r in 1 2 3 4 5 6; do
  python3 cells.py pair 1 8$r 4 c.txt; one default c.txt $O/pair_q4km.jsonl
  for v in $(printf '%s\n' default sleep forever | shuf --random-source=<(yes $r)); do python3 cells.py spin 1 9$r 4 c.txt; one $v c.txt $O/spin_$v.jsonl; done; done
touch $O/paired.done
