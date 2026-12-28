# What a CPU limit charges for

How fast does a multi-threaded program run under a Linux CPU limit (`cpu.max`, Kubernetes `limits.cpu`), and can that be known without running it under the limit?

The scheduler charges a group for every moment its threads are on a CPU, including time spent spinning at a barrier or stalled on memory. If E0(T) is the CPU time per token with T threads and no limit, and R0(T) is the speed, the prediction for a limit of c cores is

    R(T, c) = min(R0(T), c / E0(T))

The plan, written before the first run, is in [plan/PLAN.md](plan/PLAN.md), with later changes dated at the end. Files in `data/pilot/` are pilots. They set up the study and are not used as results.

## Contents

- `src/qb.cpp`: llama.cpp decode and prefill, changing the limit of its own cgroup between cells
- `src/fj.cpp`: a small fork-join program with even, uneven and memory-bound work, and a version with no barrier
- `src/ortb.py`: the same protocol for ONNX Runtime
- `scripts/cells.py`: shuffled, blocked lists of settings
- `scripts/run_qb.sh`: runs a list in its own cgroup (needs root and cgroup v2)
- `scripts/analyze.py`: the prediction against the measurement
- `src/duty.cpp`: work and sleep in turns without any limit, to see whether pauses alone slow a machine down
- `docker/`: the same test with released programs under `docker run --cpus`
- `data/`: every raw file (Raspberry Pi 5, laptop, servers by run number)
- `analysis/paper.py`: every number, table and figure from the raw files (`python analysis/paper.py out`)
- `.github/workflows/cells.yml`: the same runs on GitHub's x86 and Arm machines

`scripts/run_qb.sh` changes the CPU limit of a cgroup it creates, the kernel's bandwidth slice and the CPU governor, and puts them back at the end.

MIT licence.
