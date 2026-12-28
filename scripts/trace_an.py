"""From context-switch traces: CPU time spent while at least one team member was off the CPU.
usage: trace_an.py <outdir>"""
import gzip, json, re, sys, os
D = sys.argv[1]
pat = re.compile(r'\[(\d+)\].*?\s([\d.]+): sched_switch: prev_comm=(\S+) prev_pid=(\d+) .*?prev_state=(\S+) ==> next_comm=(\S+) next_pid=(\d+)')
print('id T c period slice | CPU s  lonely%  1/(1-lonely) | first-off to last-off ms (median) | first-on to last-on ms | run burst ms')
for l in open(D + '/cells.jsonl'):
    d = json.loads(l); T = d['T']; c = None if d['quota'] == 'max' else int(d['quota']) / d['period']
    ev = []; name = None
    for x in gzip.open(f"{D}/{d['id']}.trace.gz", 'rt'):
        m = pat.search(x)
        if not m: continue
        t = float(m[2])
        if m[3].startswith('qb'): ev.append((t, -1, int(m[4])))
        if m[6].startswith('qb'): ev.append((t, 1, int(m[7])))
    ev.sort(); 
    if not ev: continue
    end = ev[-1][0]; lo = end - d['wall']   # the measured window ends just before exit
    # team = the T busiest threads
    on = {}; busy = {}; 
    for t, s, p in ev:
        if s == 1: on[p] = t
        elif p in on: busy[p] = busy.get(p, 0) + max(0, t - max(on.pop(p), lo))
    team = set(sorted(busy, key=busy.get)[-T:]); run = set(); last = None; full = lone = 0.; offs = []; ons = []; spans = []
    g_off = None; g_on = None; at = {}
    for t, s, p in ev:
        if p not in team: continue
        if last is not None and t > lo:
            dt = t - max(last, lo); n = len(run); at[n] = at.get(n, 0) + dt
            if n == T: full += n * dt
            elif n: lone += n * dt
        last = t; before = len(run); run.add(p) if s == 1 else run.discard(p); n = len(run)
        if t > lo:
            if before == T and n == T - 1: g_off = t
            if n == 0 and g_off: offs.append(t - g_off); g_off = None
            if before == 0 and n == 1: g_on = t
            if n == T and g_on: ons.append(t - g_on); g_on = None
    f = lone / max(1e-9, full + lone); md = lambda L: sorted(L)[len(L)//2] * 1e3 if L else float('nan')
    print(d['id'], T, c, d['period'], d['slice'], '| %.2f %5.1f %.2f | %.2f | %.2f | n=%d/%d' % (full + lone, 100 * f, 1 / max(1e-9, 1 - f), md(offs), md(ons), len(offs), len(ons)), '| share of time with n running:', ' '.join('%d:%.2f' % (n, at[n] / sum(at.values())) for n in sorted(at)))
