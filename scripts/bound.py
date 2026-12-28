"""H11 and H12. usage: bound.py name=file [...]   shortfall against x = T*slice/quota and against the worst case (T-1)*slice/quota"""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import summary as S
def rank(a):
    a = np.asarray(a); u, inv, n = np.unique(a, return_inverse=True, return_counts=True); return (np.cumsum(n) - (n - 1) / 2)[inv]
for s in sys.argv[1:]:
    name, f = s.split('=', 1); rows = S.load(f.split(','))
    for mode in sorted({d['mode'] for d in rows}):
        v = []
        for x in S.score([d for d in rows if d['mode'] == mode])['cells']:
            if x['c'] >= x['T']: continue
            Q = x['c'] * x['period']; v.append((x['T'] * x['slice'] / Q, -x['err'], 100 * min(1, (x['T'] - 1) * x['slice'] / Q), x))
        X = np.array([a[0] for a in v]); L = np.array([a[1] for a in v]); B = np.array([a[2] for a in v]); e = L - B; w = v[int(e.argmax())][3]
        g = lambda m: '%.1f (n=%d)' % (np.median(L[m]), m.sum()) if m.any() else '-'
        print('%-16s cells %2d | loss median: x<=.1 %s  .1<x<1 %s  x>=1 %s | rank corr %.2f | over the bound by >3: %d, largest %+.1f at T%d c%s P%d s%d' % (name + ':' + mode, len(v), g(X <= .1001), g((X > .1001) & (X < .999)), g(X >= .999), np.corrcoef(rank(X), rank(L))[0, 1], (e > 3).sum(), e.max(), w['T'], w['c'], w['period'], w['slice']))
