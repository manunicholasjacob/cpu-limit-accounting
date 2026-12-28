cd /home/manu/quota-law; bash /mnt/c/dev/quota-law/scripts/run_qb.sh ./qb_x86_omp /home/manu/models/qwen0.5b-q4km.gguf /mnt/c/dev/quota-law/data/pilot_x86_grid.txt /mnt/c/dev/quota-law/data/pilot_x86_grid.jsonl omp
tail -1 /mnt/c/dev/quota-law/data/pilot_x86_grid.jsonl | cut -c1-200; head -3 /mnt/c/dev/quota-law/data/pilot_x86_grid.jsonl.err
