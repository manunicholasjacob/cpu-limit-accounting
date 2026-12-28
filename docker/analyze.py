"""Prediction from containers without --cpus against containers with it."""
import json, sys, statistics as st
from collections import defaultdict
g = defaultdict(list)
for p in sys.argv[1:]:
    for l in open(p):
        d = json.loads(l)
        if 'err' in d: print('ERR', d); continue
        g[(d['kind'], d['asked'] == 0, d['T'], d['limit'])].append(d)
med = lambda L, f: st.median(map(f, L)); err = defaultdict(list)
for k in sorted(g, key=str):
    kind, default, T, c = k; L = g[k]; R = med(L, lambda d: d['n'] / d['wall'])
    B = g.get((kind, False, T, None))
    if not B: print(k, 'no unlimited run with', T, 'threads', round(R, 2)); continue
    R0, E0 = med(B, lambda d: d['n'] / d['wall']), med(B, lambda d: d['usage'] / d['n'])
    pr = min(R0, c / E0) if c else R0
    print('%-6s %-8s T=%d limit=%s  %.2f/s  predicted %.2f  %+.1f%%  cpu/item %.3f of unlimited  n=%d' % (kind, 'default' if default else 'set', T, c, R, pr, 100 * (R / pr - 1), med(L, lambda d: d['usage'] / d['n']) / E0, len(L)))
    if c and c < T and not default: err[kind].append(abs(100 * (R / pr - 1)))
for k, e in err.items(): print(k, 'cells', len(e), 'median absolute error %.1f%% worst %.1f%%' % (st.median(e), max(e)))
