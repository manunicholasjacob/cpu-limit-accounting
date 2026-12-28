"""Fit nothing. Predict speed under a limit from unlimited runs of the same block set, then compare.
  E0(T) = CPU-seconds per token with no limit;  R0(T) = tokens/s with no limit
  prediction  R(T,c) = min(R0(T), c/E0(T))
usage: analyze.py <file.jsonl> [...]"""
import json, sys, statistics as st
from collections import defaultdict
rows = []
for p in sys.argv[1:]:
    for l in open(p):
        if l.startswith('{'):
            d = json.loads(l)
            if 'err' in d: print('ERR', d); continue
            rows.append(d)
g = defaultdict(list)
for d in rows:
    c = None if d['quota'] == 'max' else int(d['quota']) / d['period']
    g[(d['mode'], d['T'], c, d['period'], d['burst'], d['slice'])].append(d)
med = lambda L, f: st.median(f(d) for d in L)
base = {}
for (m, T, c, P, b, s), L in g.items():
    if c is None: base[(m, T)] = (med(L, lambda d: d['n']/d['wall']), med(L, lambda d: d['usage']/d['n']), len(L))
for k in sorted(base): print('unlimited', k, 'R0 %.2f tok/s  E0 %.2f ms CPU/tok  cores used %.3f  n=%d' % (base[k][0], base[k][1]*1e3, base[k][0]*base[k][1], base[k][2]))
print('mode T c period burst slice |  tok/s  pred  err%% | cores used/c | cpu/tok vs unlimited | throttled frac | p50 p99 max ms | n')
for k in sorted((k for k in g if k[2] is not None), key=lambda k: (k[0], k[3], k[5], k[4], k[1], k[2])):
    m, T, c, P, b, s = k; L = g[k]
    if (m, T) not in base: continue
    R0, E0, _ = base[(m, T)]; R = med(L, lambda d: d['n']/d['wall']); pr = min(R0, c/E0)
    lat = sorted(x for d in L for x in d['lat'])
    print(m, T, c, P, b, s, '| %7.2f %7.2f %+6.1f | %.3f | %.3f | %.2f | %.0f %.0f %.0f | %d' % (R, pr, 100*(R/pr-1), med(L, lambda d: d['usage']/d['wall'])/c, med(L, lambda d: d['usage']/d['n'])/E0, med(L, lambda d: d['throttled']/max(1, d['periods'])), lat[len(lat)//2], lat[int(.99*len(lat))], lat[-1], len(L)))
