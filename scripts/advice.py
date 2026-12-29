# advice.py: how well does picking the thread count with min(R0, c/E0) work, and how well does T = c rounded up?
import glob, math, os, statistics as st, sys
sys.path.insert(0, os.path.dirname(__file__)); import summary as S
def advice(fs):
    n = over = below = 0; reg, regc, meas = [], [], []   # meas: cases with two or more teams run under the limit
    for f in fs:
        r = S.score(S.load([f])); u = r['unlimited']; q = {}
        for x in r['cells']:
            if x['period'] == 100000 and x['slice'] == 5000 and x['burst'] == 0: q.setdefault(x['c'], {})[x['T']] = x['R']
        Tm = max(int(k.split('|')[1]) for k in u)
        for c, d in q.items():
            if len(d) > 1: a = max(d, key=d.get); z = max(d, key=lambda T: min(u[f'd|{T}']['R0'], c / u[f'd|{T}']['E0'])); meas.append(100 * (1 - d[z] / d[a]))
            for T in range(1, Tm + 1):   # with fewer threads than cores the limit does not bind
                if T not in d and T < c: d[T] = u[f'd|{T}']['R0']
            if len(d) < 2: continue
            b = max(d, key=d.get); p = max(d, key=lambda T: min(u[f'd|{T}']['R0'], c / u[f'd|{T}']['E0'])); k = min(Tm, math.ceil(c)); n += 1; over += b > math.ceil(c); below += b < k
            reg.append(100 * (1 - d[p] / d[b])); regc.append(100 * (1 - d[k] / d[b]))
    return dict(measured_n=len(meas), measured_right=sum(x == 0 for x in meas), measured_worst=max(meas), n=n, best_above=over, best_below=below, formula_worst=max(reg), formula_med=st.median(reg), ceil_worst=max(regc), ceil_over5=sum(x > 5 for x in regc))
if __name__ == '__main__': print(advice(['data/pi/grid_%s.jsonl' % k for k in ('q4km', 'q40', 'q80', 'llama1b')] + sorted(glob.glob('data/server/*/*_omp_grid_qb_*.jsonl'))))
