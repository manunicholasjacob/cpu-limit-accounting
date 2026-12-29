# A CPU limit bills for waiting: study plan

Written 28 December 2026, before the first pilot run. Changes after the pilot are listed at the end with dates.

## Question

When a Linux CPU limit (cgroup v2 `cpu.max`, Kubernetes `limits.cpu`) binds a barrier-synchronised program, how fast does the program run, and can that be known without running it under the limit?

## Accounting

Under a binding limit of c cores, the group consumes c CPU-seconds per second. Speed is therefore

    R(T, c) = c / E(T, c)

where E is CPU-seconds charged per token. This much is an identity. The empirical claim is that E barely changes when the limit binds, so the value measured without a limit, E0(T), can be used instead:

    R(T, c) = min( R0(T), c / E0(T) )

E0 includes time threads spend spinning at barriers and stalled on memory, because the scheduler charges both. For a program whose speed has stopped rising with threads, E0 grows with T, so extra threads lose speed under the limit even though they are harmless without it.

## Hypotheses

- H1 (prediction). On each machine and model, over all cells with c < T at the kernel defaults (period 100 ms, slice 5 ms, no burst), the median absolute error of the prediction is at most 10 percent.
- H2 (threads). Among T >= c, speed under the limit is highest at the smallest such T, and the loss from extra threads equals 1 - E0(c)/E0(T) to within 10 percentage points.
- H3 (stranding). Error grows as the period shrinks relative to slice x T: at c = 2, T = 4, speed relative to prediction is lower at period 5 or 10 ms than at 100 ms, and a smaller slice reduces the gap.
- H4 (T = c). With T = c the limit should not bind on average, yet any throttling at T = c is counted and its cost reported.
- H5 (waiting policy). Making waiting threads sleep instead of spin lowers E0 only where threads wait long enough for sleep to pay. Direction is not predicted for decode; for a deliberately unbalanced program it should help.
- H6 (prefill). Prefill is compute-bound, so E0 is nearly flat in T and extra threads cost much less under a limit than in decode.

Any hypothesis that fails is reported as failed.

## Design

One process loads the model once and changes the limit of its own cgroup between cells, so model load, page cache and placement are shared by all cells. Cells are shuffled within blocks. Every block holds every cell once. Each cell discards 0.4 s, then measures for at least 2.5 s (25 default periods) and at least 12 tokens. CPU time comes from the cgroup's `cpu.stat`. Every token's time is kept.

Unlimited cells used for the prediction come from the same blocks as the limited cells.

Sets: `grid` (T x c), `prefill` (same in prefill), `tune` (period x slice at c = 2), `burst` (burst at c = 2), `small` (reduced grid for further models and waiting policies).

Machines: Raspberry Pi 5 (Cortex-A76, Linux 6.12); laptop (i7-12700H, WSL2, Linux 6.18, which throttles tasks on return to user space); cloud virtual machines, x86 and Arm, if root and cgroup control are available.

Programs: llama.cpp b10752 with OpenMP barriers and with its own thread pool; at least three model families; a second engine.

## Analysis

Medians over blocks. Intervals by resampling blocks (10,000 draws). H1 error is computed per cell on medians, then summarised per machine and model. No cell is dropped; a run is repeated in full if the board reports undervoltage or thermal throttling, and the discarded run is kept and mentioned.

## Changes after the pilot

28 December 2026, after a pilot of one block per set on the Pi and two blocks on an Arm cloud machine:

- The pilot error was within 3 percent for most cells, so H1 is tightened: median absolute error at most 5 percent and 90th percentile at most 10 percent.
- The pilot showed cells in which the group received less CPU time than its limit allowed. Speed is therefore split into two measured factors, R(T, c) = D x c / E, where D is the share of the limit delivered. H3 is restated on D: D falls below 0.95 when slice x T is of the order of one period's quota, and E stays within 10 percent of E0.
- Added: a fork-join test program with even, uneven and memory-bound work, and ONNX Runtime with and without spinning.
- Pilot data are not used in the analysis.

Second change, 28 December 2026, 20:08 UTC, before any run used in the analysis:

- Some pilot cells on the Pi stopped for 2 to 6 seconds without throttling while a file was being copied to the board. The tool now locks the model in memory and records major page faults. Three partial starts of the Pi queue (20:03 to 20:08 UTC) were stopped for this change and are kept but not used.
- On x86 the pilot missed by up to a factor of two because CPU time per token rose under the limit. H7 is added: the rise has a part that appears without any waiting between threads (measured with a fork-join program whose barrier is removed) and a part that needs the barrier. Where the machine offers cycle counters, cycles per CPU-second are reported.

Third change, 28 December 2026, before any run described here and before any 4-CPU server data were read:

- H8 (stock programs in containers). Unmodified llama-bench (release b10752) and a PyTorch ResNet-50, each started with `docker run --cpus=c`, follow the same prediction with a median absolute error of at most 10 percent. E0 comes from the container's own `cpu.stat` in runs without `--cpus`. Each program is also run with its default thread count, and that count is recorded.
- H9 (neighbour). A second group that streams through memory raises E0. The prediction made from runs without the neighbour then overestimates speed. The prediction made from unlimited runs next to the neighbour keeps a median absolute error of at most 5 percent for T + 1 <= number of CPUs. Cells with T + 1 above the number of CPUs are reported separately, because the groups then share CPUs.
- H10 (pinning). With T = c, a cpuset of c CPUs is at least as fast as a limit of c. With T > c, no direction is predicted.

Sets added: `free` (thread counts without a limit, used inside a cpuset) and the container sets in `docker/`.

Fourth change, 28 December 2026, 20:48 UTC. Data seen when written: the 2-CPU server runs (two AMD EPYC 7763, two Neoverse-N2; `grid`, `tune`, `small`), the Pi `grid` sets for two files and the Pi pilot. Not seen: any 4-CPU server run, the Pi `tune` set, any laptop run after the pilot.

- On the 2-CPU servers the shortfall in the `tune` sets rises with x = T * slice / (c * period), the slice times the number of threads as a share of one period's quota. It was at most 3 percent for x <= 0.1 and 21 to 90 percent for x = 2. On AMD the lost speed appears as extra CPU time (one thread holds the last of the quota and spins for a throttled partner). On the Arm server it appears as undelivered quota.
- H11, tested on the sets not seen: over `tune` cells with c < T, (a) the median shortfall is at most 3 percent for x <= 0.1, (b) it is at least 10 percent for x >= 1, and (c) the rank correlation of shortfall and x is at least 0.7 on every machine.
- On the Pi several cells with small c ran up to 11 percent faster than predicted, with less CPU time per token than without a limit. No prediction is made about this. The traces will be used to check whether fewer threads run at the same time under the limit, which would lower contention for memory.

Fifth change, 28 December 2026, 20:50 UTC. Data seen and not seen: as in the fourth change.

- A worst case follows from how the kernel hands out quota. A CPU takes runtime from the group's pool one slice at a time. When the pool is empty, each of the other T - 1 CPUs can still hold up to one slice, and its thread spends that slice spinning at the barrier. At most (T - 1) * slice of each period's quota Q = c * period is lost this way, so

      c / E0(T) * (1 - min(1, (T - 1) * slice / Q))  <=  R(T, c)  <=  c / E0(T)

  The upper side assumes that the limit does not make the work itself cheaper.
- H12, tested on the sets not seen: no cell with c < T (sets `grid`, `tune`, `small`) falls below the lower side by more than 3 percentage points of c / E0(T). On the data already seen (four servers, two Pi sets, 124 cells) the largest excess was 0.7 points.
- The hybrid-core laptop is expected to break the bound, because the pilot showed that its CPU time per unit of work rises under a limit even without a barrier.

Sixth change, 28 December 2026, 20:59 UTC, after the first four 4-CPU server runs (two AMD EPYC 9V74, two Neoverse-N2) were scored:

- H1 and H11 held on all four. H12 as written failed: 2 of 384 cells lie more than 3 points below the lower side (by 3.3 and 4.8 points). Both have a 500 ms period, so a 2.5 s window holds only five periods and can start or end inside one. This result stands as reported.
- Added: set `long`, the 500 ms cells of `tune` measured for 20 s. If the misses come from the short window, no `long` cell falls more than 1 point below the lower side.

Result, 28 December 2026, 21:03 UTC, Pi `tune` set (Q4_K_M file): H12 held (0 of 40 cells). H11 (a) and (b) held, with a median shortfall below zero for x <= 0.1 and of 26 percent for x >= 1. H11 (c) failed: the rank correlation is 0.29. Between x = 0.1 and 1 the Pi runs a little faster than predicted (median 2.6 percent), so the shortfall does not rise steadily with x.

Result, 28 December 2026, 21:12 UTC, `long` set on four more server runs (two EPYC 9V74, two Neoverse-N2): 0 of 24 cells miss H12's 3-point margin, but 2 of 24 lie more than 1 point below the lower side (2.8 and 1.9 points), so the statement registered with the sixth change failed. A short window is not the whole explanation. The CPU time per token without a limit differs by 1 to 16 percent between blocks of one server run, and every miss is in a cell where the formula allows a loss of 2 percent or less, so a small drift is enough to cross the line. The paper reports the bound together with this spread.

Result, 28 December 2026, 21:13 UTC, containers, neighbour and pinning, one run per machine:

- H8 held. Median absolute error with `docker run --cpus`: llama-bench 3.8 percent (Xeon 8573C) and 2.6 percent (Neoverse-N2), ResNet-50 in PyTorch 5.4 and 4.2 percent. Worst cell 9.9 percent.
- H9 held on Neoverse-V3 (3.3 percent) and failed on Xeon 6975P-C (9.9 percent) for T + 1 <= 4. On both, the prediction from runs without the neighbour was off by more (15 and 20 percent).
- H10 failed. With T = c, pinning was 1 to 6 percent slower than the limit on both machines. With T > c it was slower by up to 63 percent.
- With 4 threads and the neighbour on 4 CPUs, speed fell by 87 and 99 percent whether or not there was a limit, because the threads spin for a team member that has lost its CPU.
- Repeats on further machines are run with new seeds, unchanged.

Seventh change, 28 December 2026, 21:57 UTC, after the laptop sets (`grid`, `tune`, `small` with c2000 and n2000) were scored:

- H1 failed on the laptop: median absolute error 53 percent. H12 failed there as expected. H7 held: CPU time per unit of work roughly doubles under a limit even in the program without a barrier (median shortfall 48 percent), and barrier work adds more only in some cells.
- H13, new. The rise is the laptop's response to pauses and not a cost of the limit itself. `src/duty.cpp` uses no limit: T independent threads work for part of each period and then sleep together. On the laptop the CPU time per step rises by at least 20 percent (median over the 100 ms cells with T >= 3 and at most 50 ms of work). On the servers it stays within 5 percent. One noisy trial on the laptop, with a file copy running, was seen before this was written and is not used.

Result, 28 December 2026, 22:12 UTC:

- H13 held. After pauses, with no limit, the laptop needs 1.89 times the CPU time per step (median of the 12 registered cells, 8 repetitions). On four server runs the ratio is 1.001 to 1.006.
- Repeats of the container test on four more server runs: llama-bench 1.7, 2.3, 2.2 and 10.2 percent median error, ResNet-50 2.9, 4.0, 4.9 and 3.9 percent. H8 failed for llama-bench on one Xeon 6975P-C run (10.2 percent).
- Repeats of the neighbour test on four more runs: 1.0, 0.9, 3.3 and 2.1 percent for T + 1 <= 4. H9 held on all four, including two runs on the processor type on which the first run failed.
- H10 failed again in most cells with T = 1 or 2 and held in others. With T > c pinning was slower in every cell.
- llama.cpp's own thread pool (`pool` barrier): H1 held (3.9 and 4.8 percent median) with a 90th percentile of 7.1 and 10.6 percent, so the second part of H1 failed on one run. H12 missed in 2 of 100 cells (by 3.1 and 3.3 points).

Result, 28 December 2026, 23:55 UTC, remaining Pi sets:

- H5 held for uneven work (one thread has twice the work): four spinning threads are charged 1.60 times the CPU time of one thread per step, sleeping threads 1.01 times. For decode sleeping did not lower the charge (162 against 157 ms per token).
- H6 held: in prefill the charge per token grows by 7 percent from one thread to four, and four threads at c = 2 lose 5 percent (57 percent in decode).
- H1 held for prefill, the Q8_0 file and Llama-3.2-1B. In the synthetic program it held for all variants except memory reading (`t64`), which ran faster than predicted (90th percentile 10.8 percent spinning, 14.7 sleeping; the sleeping variant's median is 7.1).
- Traces on the Pi: the charge stays below 1 / (1 - share of CPU time with part of the team stopped) in all 16 settings.
- No data: the 1.5B model was killed for lack of memory once locked, and is left out. The first ONNX Runtime sets failed because the module was missing for root, and are run again unchanged.

Result, 29 December 2026, 00:25 UTC, ONNX Runtime on the Pi: H1 held for both networks with spinning and with sleeping threads (median error 1.4, 1.3, 2.7 and 0.8 percent, 90th percentile at most 8.4 percent). The largest miss is 25 percent (MobileNetV2, four spinning threads, half a core), inside the 30 percent that the worst case allows. With sleeping threads that setting is 4 percent faster than predicted.

Eighth change, 29 December 2026, 00:24 UTC, after a referee-style review and a second look at the traces:

- The kernel charges run time at timer ticks, so a thread can run past its slice by up to one tick J (4 ms at 250 Hz). The largest loss is therefore (T - 1) * (s + J) per period, not (T - 1) * s. Applied to the data already seen, this leaves 2 of 528 cells more than 3 points over (4 without J). It is a correction made after seeing the data.
- H14, new data. Set `pair` runs an unlimited cell right before every limited one, so that E0 is as recent as possible. With this baseline, no cell falls more than 1 point below the lower side with s + J. If the misses came from drift on shared servers, this holds.
- The traces show why the loss looks different on Arm and x86. On the Neoverse servers waiting threads go to sleep (state S) many times per period, and on EPYC they almost never do. libgomp spins for a fixed number of steps, and a step is much shorter on the Arm machines.
- H15, new data. Only the spinning time decides the form of the loss. At period/slice 5/5, 10/20 and 20/20 ms with 4 threads and 2 cores: with GOMP_SPINCOUNT=0 the charge stays within 10 percent of E0 on every server, x86 included, and the loss is undelivered quota; with GOMP_SPINCOUNT=infinite at least 95 percent of the quota is delivered on every server, Arm included, and the loss is extra charge.

Ninth change, 29 December 2026, 00:26 UTC, after an independent recount of all numbers:

- Table of default settings: six server sets (the quiet half of the neighbour runs) and four Pi sets (sleeping threads, always-spinning threads, own pool twice) were scored but not listed. They are listed now. 23 of 28 sets meet both marks of H1; the five that miss are two Xeon 6975P-C sets of three blocks, the N2 own-pool set, and the Pi with sleeping and with always-spinning threads.
- Repeated rounds in one file had been counted as one block. They are separate blocks now. This changes the neighbour and pinning numbers.
- Between sets on the Pi the CPU time per token of the same setting moved (Q4_0, four threads: 183 and 140 ms), and the sets with sleeping and spinning threads were run hours apart. New set `paired`: default, sleep, spin forever, OMP_WAIT_POLICY=active and the Q4_0 file, back to back in random order, ten rounds.
- H16, new data. (a) With four threads and no limit, sleeping threads are charged at least 5 percent less per token than with the default. (b) For each variant, E0(4) of the ten rounds stays within 10 percent of its median. If (b) fails, one unlimited run is not enough and the paper has to say how many are.
- The Pi also runs the sets of H14 (`pair`) and H15 (`spin`).

Result, 29 December 2026, 00:59 UTC, H14 and H15 on four servers (Xeon 8573C, Xeon 8370C, two Neoverse-N2; CONFIG_HZ is 1000 there, so J is 1 ms):

- H14 held: none of 48 cells falls more than 1 point below the lower side (largest 0.2), when the unlimited run comes right before the limited one. It would also have held without J, so these runs do not show that J is needed.
- H15 held on all four. With 4 threads and 2 cores, sleeping threads are charged 0.95 to 1.01 times E0 and the loss is quota not received; threads that spin forever receive all of the quota and are charged up to 27 times E0, on Arm as on x86.
- Not registered: sleeping also makes the loss much smaller. At 20/20 ms it is 6 to 13 percent against 47 to 69 percent with the default.
- The last point is relative to each variant's own prediction. Sleeping threads are slower to begin with: 0.46 to 0.64 of the default speed without a limit and 0.70 to 0.91 of it under two cores at 100/5 ms. They come out ahead only when the period is short or the slice is long (1.1 to 2.6 times the default at 20/20 ms).

Result, 29 December 2026, 01:41 UTC, H14 to H16 on the Pi:

- H14 held: none of 12 cells below the lower side.
- H15, sleeping: the loss is again quota not received, but the charge does not stay within 10 percent of E0. It falls, to 0.87, 0.82 and 0.83 of E0 at 5/5, 10/20 and 20/20 ms. That half fails on the Pi as worded. H15, never sleeping: held, all of the quota is received and the charge rises up to 3.2 times.
- H16 (a) failed: back to back, sleeping threads are charged 2.4 percent more per token than the default (161 against 157 ms), in all ten rounds.
- H16 (b) held for four threads: E0(4) stays within 1.5 percent of its median over ten rounds for all five variants. Between sets run hours apart it moved far more: 157, 184 and 198 ms for the same file and setting. We do not know why. With one thread E0 is not stable when idle helper threads spin (59 or 148 ms, depending on whether the helpers were started).
- The five paired sets are default-setting tests and are listed in the table. The sets with sleeping, never sleeping and active threads miss the 90th percentile mark (10.7, 11.1, 11.2).
