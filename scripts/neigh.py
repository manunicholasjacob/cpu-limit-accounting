"""H9 and H10. usage: neigh.py <folder of one extra.yml run> <number of CPUs>"""
import glob, sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import summary as S
D, N = sys.argv[1], int(sys.argv[2]); one = lambda p: S.score(S.load([glob.glob(f'{D}/**/*_{p}_s*.jsonl', recursive=True)[0]]))
a, b = one('alone'), one('neigh')
print('E0 with the neighbour / alone:', ' '.join('T%s %.3f' % (k[-1], b['unlimited'][k]['E0'] / a['unlimited'][k]['E0']) for k in sorted(a['unlimited'])))
res = {}
for x in b['cells']:
    if x['c'] >= x['T']: continue
    u = a['unlimited'][f"d|{x['T']}"]; old = min(u['R0'], x['c'] / u['E0']); room = x['T'] + 1 <= N
    res.setdefault(room, []).append((x['err'], 100 * (x['R'] / old - 1))); print('T%d c%s R %.2f | error from runs beside it %+.1f | from runs alone %+.1f' % (x['T'], x['c'], x['R'], *res[room][-1]))
for room, v in res.items():
    v = np.array(v); print('T+1 <= CPUs' if room else 'T+1 > CPUs', 'cells', len(v), 'median |error| beside %.1f alone %.1f' % tuple(np.median(np.abs(v), axis=0)))
R = {(x['T'], x['c']): x['R'] for x in a['cells']}
for c, s in ((1, '0'), (2, '0-1'), (3, '0-2')):
    p = one('cpuset' + s)['unlimited']; print('cpuset of', c, '|', '  '.join('T%d pinned %.2f limit %s' % (T, p[f'd|{T}']['R0'], '%.2f' % R[(T, float(c))] if (T, float(c)) in R else '-') for T in range(1, N + 1) if f'd|{T}' in p))
