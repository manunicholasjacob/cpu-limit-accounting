"""Score the registered hypotheses. usage: summary.py [-o out.json] name=file[,file...] [...]
Block bootstrap: blocks are resampled whole, 10,000 draws. Nothing is fitted and no cell is dropped."""
import json, sys, re
from collections import defaultdict
import numpy as np
DRAWS = 10000

def load(files):
    rows = []
    for fi, p in enumerate(files):
        seen, rnd = set(), 0   # a repeated id starts a new round of the same cells file
        for l in open(p):
            if not l.startswith('{'): continue
            d = json.loads(l)
            if 'err' in d: raise SystemExit(f'{p}: failed cell {d}')
            b = re.search(r'\.b(\d+)\.', d['id']).group(1)
            if d['id'] in seen: seen, rnd = set(), rnd + 1
            seen.add(d['id']); d['block'] = (fi, rnd, b); d['c'] = None if d['quota'] == 'max' else int(d['quota']) / d['period']
            rows.append(d)
    return rows

def table(rows, f):
    """cell -> array over blocks (mean if a block holds a cell twice)"""
    blocks = sorted({d['block'] for d in rows}); ix = {b: i for i, b in enumerate(blocks)}
    t = defaultdict(lambda: [[] for _ in blocks])
    for d in rows: t[(d['mode'], d['T'], d['c'], d['period'], d['burst'], d['slice'])][ix[d['block']]].append(f(d))
    return {k: np.array([np.mean(x) if x else np.nan for x in v]) for k, v in t.items()}, len(blocks)

def score(rows, seed=1, crit=lambda k: k[2] < k[1]):
    R, nb = table(rows, lambda d: d['n'] / d['wall']); E, _ = table(rows, lambda d: d['usage'] / d['n'])
    U, _ = table(rows, lambda d: d['usage'] / d['wall']); TH, _ = table(rows, lambda d: d['throttled'] / max(1, d['periods']))
    base = {(k[0], k[1]): k for k in R if k[2] is None}
    cells = [k for k in R if k[2] is not None and (k[0], k[1]) in base]
    idx = np.random.default_rng(seed).integers(0, nb, (DRAWS, nb)); idx = np.vstack([np.arange(nb), idx])
    med = lambda a: np.nanmedian(a[idx], axis=1)
    out, errs = [], []
    for k in sorted(cells, key=lambda k: (k[0], k[3], k[5], k[4], k[1], k[2])):
        b = base[(k[0], k[1])]; r, r0, e, e0 = med(R[k]), med(R[b]), med(E[k]), med(E[b])
        err = 100 * (r / np.minimum(r0, k[2] / e0) - 1)
        out.append(dict(mode=k[0], T=k[1], c=k[2], period=k[3], burst=k[4], slice=k[5], R=r[0], pred=min(r0[0], k[2] / e0[0]), err=err[0], lo=np.percentile(err[1:], 2.5), hi=np.percentile(err[1:], 97.5),
                        E_ratio=e[0] / e0[0], E_lo=np.percentile(e[1:] / e0[1:], 2.5), E_hi=np.percentile(e[1:] / e0[1:], 97.5), D=float(np.nanmedian(U[k])) / k[2], throttled=float(np.nanmedian(TH[k]))))
        if crit(k): errs.append(np.abs(err))
    h = None
    if errs:
        a = np.array(errs); m = np.median(a, axis=0); p = np.percentile(a, 90, axis=0)
        h = dict(cells=len(errs), blocks=nb, median=m[0], median_ci=[np.percentile(m[1:], 2.5), np.percentile(m[1:], 97.5)], p90=p[0], p90_ci=[np.percentile(p[1:], 2.5), np.percentile(p[1:], 97.5)], worst=a[:, 0].max())
    un = {f'{m}|{T}': dict(R0=float(np.nanmedian(R[b])), E0=float(np.nanmedian(E[b]))) for (m, T), b in base.items()}
    return dict(H1=h, cells=out, unlimited=un)

if __name__ == '__main__':
    a = sys.argv[1:]; dst = None
    if a[0] == '-o': dst, a = a[1], a[2:]
    res = {}
    print('%-22s %5s %6s  %-22s %-22s %6s  %s' % ('set', 'cells', 'blocks', 'median |error| % [CI]', '90th pct % [CI]', 'worst', 'E inflation median, max | D min'))
    for s in a:
        name, files = s.split('=', 1); rows = load(files.split(','))
        for mode in sorted({d['mode'] for d in rows}):
            r = score([d for d in rows if d['mode'] == mode]); res[f'{name}:{mode}'] = r; h = r['H1']
            if not h: continue
            z = [x for x in r['cells'] if x['c'] < x['T']]
            print('%-22s %5d %6d  %5.2f [%5.2f, %5.2f]   %6.2f [%5.2f, %5.2f]   %6.2f  %.3f %.3f | %.3f' % (f'{name}:{mode}', h['cells'], h['blocks'], h['median'], *h['median_ci'], h['p90'], *h['p90_ci'], h['worst'], np.median([x['E_ratio'] for x in z]), max(x['E_ratio'] for x in z), min(x['D'] for x in z)))
    if dst: json.dump(res, open(dst, 'w'), indent=1, default=float)
