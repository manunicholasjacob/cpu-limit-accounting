#!/bin/bash
# Default thread counts chosen under a 2-core limit (no cpuset). Run as root in WSL.
G=/sys/fs/cgroup/qdef; mkdir -p $G; echo "200000 100000" > $G/cpu.max; echo $BASHPID > $G/cgroup.procs
echo "nproc=$(nproc) cpu.max=$(cat $G/cpu.max)"
PY=/home/manu/qexp_x86/venv/bin/python
$PY - <<'P'
import os
print('os.cpu_count', os.cpu_count(), 'affinity', len(os.sched_getaffinity(0)))
import torch; print('torch', torch.__version__, torch.get_num_threads())
for m in ('onnxruntime','openvino','numpy'):
    try:
        x=__import__(m); print(m, x.__version__)
    except Exception as e: print(m,'absent')
P
which java go ollama docker | tr '\n' ' '
