#!/bin/bash
# run_qb.sh <binary> <model> <cells file> <out.jsonl> [omp|pool] [poll]   (root)
# Puts the tool in its own cgroup v2 group so that it can change its own limit between cells.
G=/sys/fs/cgroup/quotalaw; mkdir -p $G || exit 1
grep -qw cpu $G/cgroup.controllers || echo +cpu > /sys/fs/cgroup/cgroup.subtree_control
GOV=/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
OLD=$(cat $GOV 2>/dev/null); [ -n "$OLD" ] && for g in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do echo performance > $g; done
echo "# start $(date -u +%FT%TZ) kernel=$(uname -r) bin=$(sha256sum $1 | cut -c1-16) model=$(basename $2) gomp_spin=${GOMP_SPINCOUNT:-unset} wait=${OMP_WAIT_POLICY:-unset} barrier=${5:-omp} poll=${6:-} governor=$OLD load=$(cut -d' ' -f1-3 /proc/loadavg)" >> $4
( echo $BASHPID > $G/cgroup.procs; exec "$1" "$2" $G ${5:-omp} ${6:-50} < "$3" >> "$4" 2>> "$4.err" )
echo "# end $(date -u +%FT%TZ) rc=$? $(vcgencmd get_throttled 2>/dev/null) load=$(cut -d' ' -f1-3 /proc/loadavg)" >> $4
[ -n "$OLD" ] && for g in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do echo $OLD > $g; done
echo 5000 > /proc/sys/kernel/sched_cfs_bandwidth_slice_us
