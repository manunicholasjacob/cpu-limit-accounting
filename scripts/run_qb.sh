#!/bin/bash
# run_qb.sh <binary> <model> <cells file> <out.jsonl> [omp|pool] [poll]   (root)
# Puts the tool in its own cgroup v2 group so that it can change its own limit between cells.
G=/sys/fs/cgroup/quotalaw; mkdir -p $G || exit 1
grep -qw cpu $G/cgroup.controllers || echo +cpu > /sys/fs/cgroup/cgroup.subtree_control
# CPUSET=0-1 pins the group; NEIGH="<fj binary> <cells line>" keeps a second, unlimited group running beside it
if [ -n "$CPUSET" ]; then grep -qw cpuset $G/cgroup.controllers || echo +cpuset > /sys/fs/cgroup/cgroup.subtree_control; echo "$CPUSET" > $G/cpuset.cpus || exit 1; fi
if [ -n "$NEIGH" ]; then H=/sys/fs/cgroup/quotalaw_n; mkdir -p $H; ( echo $BASHPID > $H/cgroup.procs; echo "${NEIGH#* }" | exec ${NEIGH%% *} none $H > /dev/null 2>&1 ) & sleep 2; [ -n "$(cat $H/cgroup.procs)" ] || exit 1; fi
GOV=/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
OLD=$(cat $GOV 2>/dev/null); [ -n "$OLD" ] && for g in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do echo performance > $g; done
echo "# start $(date -u +%FT%TZ) kernel=$(uname -r) bin=$(sha256sum $1 | cut -c1-16) model=$(basename $2) gomp_spin=${GOMP_SPINCOUNT:-unset} wait=${OMP_WAIT_POLICY:-unset} barrier=${5:-omp} poll=${6:-} cpuset=${CPUSET:-all} neighbour=${NEIGH:+yes} governor=$OLD load=$(cut -d' ' -f1-3 /proc/loadavg)" >> $4
( echo $BASHPID > $G/cgroup.procs; exec "$1" "$2" $G ${5:-omp} ${6:-50} < "$3" >> "$4" 2>> "$4.err" )
echo "# end $(date -u +%FT%TZ) rc=$? $(vcgencmd get_throttled 2>/dev/null) load=$(cut -d' ' -f1-3 /proc/loadavg)" >> $4
[ -n "$OLD" ] && for g in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do echo $OLD > $g; done
echo 5000 > /proc/sys/kernel/sched_cfs_bandwidth_slice_us
[ -n "$NEIGH" ] && { cat $H/cpu.stat | head -1 | sed 's/^/# neighbour /' >> $4; for p in $(cat $H/cgroup.procs); do kill $p; done; sleep 1; rmdir $H; }
[ -n "$CPUSET" ] && echo > $G/cpuset.cpus
exit 0
