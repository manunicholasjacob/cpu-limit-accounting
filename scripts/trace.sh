#!/bin/bash
# trace.sh <binary> <model> <cells file> <outdir> [omp|pool] [poll]   (root) one context-switch trace per cell
TR=/sys/kernel/tracing; mountpoint -q $TR || mount -t tracefs none $TR; mkdir -p $4; G=/sys/fs/cgroup/quotalaw; mkdir -p $G
C=$(basename $1 | cut -c1-15)
echo 0 > $TR/tracing_on; echo nop > $TR/current_tracer; echo mono > $TR/trace_clock; echo 16384 > $TR/buffer_size_kb
echo "prev_comm==\"$C\" || next_comm==\"$C\"" > $TR/events/sched/sched_switch/filter
echo 1 > $TR/events/sched/sched_switch/enable
while read -r l; do id=$(echo $l | cut -d' ' -f1); echo > $TR/trace; echo 1 > $TR/tracing_on
  ( echo $BASHPID > $G/cgroup.procs; echo "$l" | exec "$1" "$2" $G ${5:-omp} ${6:-50} >> $4/cells.jsonl )
  echo 0 > $TR/tracing_on; cat $TR/trace | grep sched_switch | gzip > $4/$id.trace.gz; done < $3
echo 0 > $TR/events/sched/sched_switch/enable; echo 0 > $TR/events/sched/sched_switch/filter; echo 1408 > $TR/buffer_size_kb
