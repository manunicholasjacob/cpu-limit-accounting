cd /home/manu/quota-law; uname -r; D=/mnt/c/dev/quota-law/data; rm -f $D/pilot_fj.jsonl
bash /mnt/c/dev/quota-law/scripts/run_qb.sh ./qb_x86_fj none $D/pilot_fj.txt $D/pilot_fj.jsonl omp; mount -t tracefs none /sys/kernel/tracing 2>/dev/null; ls /sys/kernel/tracing/events/sched | head -30 | tr '\n' ' '
