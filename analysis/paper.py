"""Every number, table and figure of the paper from the raw files. usage: python analysis/paper.py <output folder>
Writes numbers.tex (one macro per number), tab_*.tex, fig_*.pdf and results.json."""
import glob, gzip, io, json, os, re, statistics as st, sys, tarfile
from collections import defaultdict
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT + '/scripts'); import summary as S
DATA = ROOT + '/data'; OUT = sys.argv[1] if len(sys.argv) > 1 else ROOT + '/analysis/out'; os.makedirs(OUT, exist_ok=True)
N, RES = {}, {}
def num(name, v, fmt='%.1f'):
    s = v if isinstance(v, str) else fmt % v; s = re.sub(r'^-(?=[\d.])', '$-$', s); assert re.fullmatch('[A-Za-z]+', name), name; assert name not in N, name; N[name] = s
def one(pat):
    f = glob.glob(f'{DATA}/{pat}'); assert len(f) == 1, (pat, f); return f[0]
def score(f, mode='d'):   # J: one timer tick, 1 ms on the servers (CONFIG_HZ=1000), 4 ms on the Pi and under WSL (250)
    z = S.score([d for d in S.load([f]) if d['mode'] == mode])
    for x in z['cells']: x['J'] = 1000 if '/server/' in f.replace('\\', '/') else 4000
    return z
MACH = {}
for d in sorted(glob.glob(DATA + '/server/5*')):
    t = open(glob.glob(d + '/*machine*')[0]).read(); g = lambda k: re.search(k + r':\s*(.+)', t)[1].strip()
    m = g('Model name'); MACH[os.path.basename(d)] = (m.replace(' 64-Core Processor', '').replace(' 80-Core Processor', '').replace('AMD ', '').replace('INTEL(R) XEON(R) PLATINUM', 'Xeon').replace('Intel(R) Xeon(R) Platinum', 'Xeon').replace('Intel(R) Xeon(R)', 'Xeon').replace(' CPU @ 2.80GHz', ''), int(re.search(r'\nCPU\(s\):\s*(\d+)', t)[1]))
under = lambda r: [x for x in r['cells'] if x['c'] < x['T']]
loss_bound = lambda x: 100 * min(1, (x['T'] - 1) * (x['slice'] + x['J']) / (x['c'] * x['period']))
defaults = lambda x: x['period'] == 100000 and x['slice'] == 5000 and x['burst'] == 0

# ---------- 1. default settings (H1), one row per run
rows, SC, TU = [], [], []
def h1(group, where, prog, f, mode='d', main=True):
    r = score(f, mode); h = r['H1']; c = under(r); rows.append((group, where, prog, h, c)); 
    for x in c: SC.append((group, where, prog, main, x['pred'] / r['unlimited'][f"{mode}|{x['T']}"]['R0'], x['R'] / r['unlimited'][f"{mode}|{x['T']}"]['R0'], x))
    return r
P = DATA + '/pi/'; pi = 'Pi 5'
GRID = h1('pi', pi, 'Q4\\_K\\_M', P + 'grid_q4km.jsonl')
h1('pi', pi, 'Q4\\_0', P + 'grid_q40.jsonl')
for n, l in (('grid_q80', 'Q8\\_0'), ('grid_llama1b', 'Llama-3.2-1B Q4\\_0')):
    if os.path.exists(P + n + '.jsonl') and open(P + n + '.jsonl').read().rstrip().split('\n')[-1].startswith('# end'): h1('pi', pi, l, P + n + '.jsonl')
for n, l in (('gomp0', 'threads sleep'), ('active', 'threads always spin'), ('pool50', 'own thread pool'), ('pool0', 'own pool, threads sleep')): h1('pi', pi, 'Q4\\_K\\_M, ' + l, P + n + '_q4km.jsonl')
for n, l in (('default', 'Q4\\_K\\_M'), ('sleep', 'Q4\\_K\\_M, threads sleep'), ('forever', 'Q4\\_K\\_M, threads never sleep'), ('active', 'Q4\\_K\\_M, threads always spin'), ('q40', 'Q4\\_0')): h1('pi', pi, l + ', second set', P + f'paired_{n}.jsonl')
for n in ('spin', 'nospin'):   # ONNX Runtime: one row per network and way of waiting
    if os.path.exists(P + f'ort_{n}.done'):
        for m, l in (('m0', 'MobileNetV2'), ('m1', 'ResNet-50')): h1('pi', pi, l + (', threads sleep' if n == 'nospin' else ', threads spin'), P + f'ort_{n}.jsonl', m)
RUNS = {}
for d in sorted(glob.glob(DATA + '/server/5*')):
    i = os.path.basename(d)
    for f in glob.glob(d + '/*_omp_grid_qb_*.jsonl'): RUNS[i] = h1('server', '%s, %d CPUs' % MACH[i], 'Q4\\_0', f)
for i in sorted(MACH):
    for f in glob.glob(f'{DATA}/server/{i}/*_pool_small_qb_*.jsonl'): h1('server', '%s, %d CPUs' % MACH[i], 'Q4\\_0, own thread pool', f)
for i in sorted(MACH):   # the quiet half of the neighbour runs is a default-setting test of its own
    for f in glob.glob(f'{DATA}/server/{i}/*_alone_s*.jsonl'): h1('server', '%s, %d CPUs' % MACH[i], 'Q4\\_0, second set', f)
LAP = h1('laptop', 'Core i7-12700H, 20 CPUs', 'Q4\\_K\\_M', DATA + '/laptop/lap_grid.jsonl')
with open(OUT + '/tab_default.tex', 'w', newline='\n') as f:
    prev = None
    for g, w, p, h, c in rows:
        if prev and g != prev: f.write('\\midrule\n')
        prev = g
        f.write('%s & %s & %d & %d & %.1f [%.1f, %.1f] & %.1f & %.1f & %.2f & %.2f \\\\\n' % (w, p, h['blocks'], h['cells'], h['median'], *h['median_ci'], h['p90'], h['worst'], np.median([x['E_ratio'] for x in c]), min(x['D'] for x in c)))
sv = [r for r in rows if r[0] == 'server']; pv = [r for r in rows if r[0] == 'pi']; nl = sv + pv
num('NServerGrid', len(sv), '%d'); num('NPiGrid', len(pv), '%d')
num('MedLo', min(r[3]['median'] for r in nl)); num('MedHi', max(r[3]['median'] for r in nl)); num('NMedOver', sum(r[3]['median'] > 5 for r in nl), '%d'); num('NRowsPass', sum(r[3]['median'] <= 5 and r[3]['p90'] <= 10 for r in nl), '%d'); num('NRowsFail', sum(r[3]['median'] > 5 or r[3]['p90'] > 10 for r in nl), '%d'); num('NinetyHi', max(r[3]['p90'] for r in nl)); num('NinetyLo', min(r[3]['p90'] for r in nl)); num('WorstAll', max(r[3]['worst'] for r in nl))
num('WorstPi', max(x['err'] for r in pv for x in r[4])); num('NRowsOver', sum(r[3]['p90'] > 10 for r in nl), '%d'); num('NRows', len(nl), '%d')
al = np.array([abs(x['err']) for r in nl for x in r[4]]); num('NCellsDefault', len(al), '%d'); num('MedAll', np.median(al)); num('WithinFive', 100 * np.mean(al <= 5), '%.0f'); num('WithinTen', 100 * np.mean(al <= 10), '%.0f')
num('LapMed', rows[-1][3]['median'], '%.0f'); num('LapWorst', rows[-1][3]['worst'], '%.0f'); num('LapE', np.median([x['E_ratio'] for x in rows[-1][4]]))
free = []   # the usual assumption: more threads than the limit do no harm, so speed is that of c threads
for r in [GRID] + list(RUNS.values()):
    for x in under(r):
        if x['c'] in (1., 2., 3.): free.append(100 * (r['unlimited'][f"d|{int(x['c'])}"]['R0'] / x['R'] - 1))
num('FreeN', len(free), '%d'); num('FreeMed', np.median(free), '%.0f'); num('FreeWorst', max(free), '%.0f')
cu = [r['unlimited'][f'd|{T}']['R0'] * r['unlimited'][f'd|{T}']['E0'] / T for r in [GRID] + list(RUNS.values()) for T in range(1, 5) if f'd|{T}' in r['unlimited']]
RES['cores_used_over_T'] = [min(cu), max(cu)]

# ---------- 1b. prefill (H6), waiting awake or asleep (H5), memory-bound synthetic work
pf = score(P + 'prefill_q4km.jsonl', 'p'); up = pf['unlimited']; q = {(x['T'], x['c']): x for x in pf['cells']}
num('PreMed', pf['H1']['median']); num('PreWorst', pf['H1']['worst']); num('PreE', 100 * (up['p|4']['E0'] / up['p|1']['E0'] - 1), '%.0f'); num('PreLoss', 100 * (1 - q[(4, 2.)]['R'] / q[(2, 2.)]['R']), '%.0f')
FJ = {(n, m): score(P + f + '.jsonl', m) for n, f in (('Spin', 'fj'), ('Sleep', 'fj_gomp0')) for m in ('n2000', 'c2000', 'i2000', 't64', 'c100')}
for n in ('Spin', 'Sleep'):
    r = FJ[(n, 'i2000')]; q = {(x['T'], x['c']): x for x in r['cells']}
    num('Uneven' + n, r['unlimited']['i2000|4']['E0'] / r['unlimited']['i2000|1']['E0'], '%.2f'); num('UnevenR' + n, 100 * (q[(4, 2.)]['R'] / q[(2, 2.)]['R'] - 1), '%.0f')
at = lambda n: next(x['R'] for x in FJ[(n, 'i2000')]['cells'] if (x['T'], x['c']) == (4, 2.)); num('UnevenGain', 100 * (at('Sleep') / at('Spin') - 1), '%.0f')
def naive(f, m): q = score(P + f + '.jsonl', m); return st.median(abs(100 * (x['R'] / (q['unlimited'][f"{m}|{x['T']}"]['R0'] * x['c'] / x['T']) - 1)) for x in under(q))   # speed taken as R0 * c / T
num('NaiveUneven', naive('fj_gomp0', 'i2000'), '%.0f'); num('NaiveMobile', naive('ort_nospin', 'm0'), '%.0f'); num('NaiveText', naive('grid_q4km', 'd')); num('RuleUneven', FJ[('Sleep', 'i2000')]['H1']['median'], '%.2f'); num('RuleMobile', score(P + 'ort_nospin.jsonl', 'm0')['H1']['median'])
RES['fj'] = {' '.join(k): [v['H1']['median'], v['H1']['p90'], v['H1']['worst']] for k, v in FJ.items()}
num('ArithHi', max(v['H1']['median'] for k, v in FJ.items() if k[1] != 't64')); num('ArithWorst', max(v['H1']['worst'] for k, v in FJ.items() if k[1] != 't64')); num('ArithFast', max(x['err'] for (n, m), v in FJ.items() if m != 't64' for x in v['cells'] if x['c'] < x['T'])); num('StreamLo', min(FJ[(n, 't64')]['H1']['median'] for n in ('Spin', 'Sleep'))); num('StreamHi', max(FJ[(n, 't64')]['H1']['median'] for n in ('Spin', 'Sleep'))); num('StreamFast', max(x['err'] for n in ('Spin', 'Sleep') for x in FJ[(n, 't64')]['cells'] if x['c'] < x['T']), '%.0f')
W = {n: score(P + f + '_q4km.jsonl') for n, f in (('Yield', 'gomp0'), ('Active', 'active'))}
num('DecodeSleepE', 1e3 * W['Yield']['unlimited']['d|4']['E0'], '%.0f'); num('DecodeSpinE', 1e3 * W['Active']['unlimited']['d|4']['E0'], '%.0f'); num('ActiveOneE', W['Active']['unlimited']['d|1']['E0'] / GRID['unlimited']['d|1']['E0'])

at4 = lambda n: next(x['err'] for x in score(P + f'ort_{n}.jsonl', 'm0')['cells'] if (x['T'], x['c']) == (4, .5)); num('OrtSpinWorst', -at4('spin'), '%.0f'); num('OrtSleepSame', at4('nospin'), '%.0f')

# ---------- 2. threads (H2) on the Pi: speeds at c = 2 and measured against predicted loss
u = GRID['unlimited']; g = {(x['T'], x['c']): x for x in GRID['cells'] if defaults(x)}
for T, w in zip((1, 2, 3, 4), ('One', 'Two', 'Three', 'Four')): num('PiFree' + w, u[f'd|{T}']['R0']); num('PiE' + w, 1e3 * u[f'd|{T}']['E0'], '%.0f')
for T, w in ((2, 'Two'), (3, 'Three'), (4, 'Four')): num('PiLim' + w, g[(T, 2.0)]['R'])
H2 = []
for grp, w, p, h, c in nl:
    r = [q for q in SC if q[1] == w and q[2] == p]
for name, r in [('Pi', GRID)] + [(i, RUNS[i]) for i in RUNS if MACH[i][1] == 4]:
    q = {(x['T'], x['c']): x for x in r['cells'] if defaults(x)}
    for c in (1., 2., 3.):
        for T in range(int(c) + 1, 5): H2.append((name, c, T, 100 * (1 - q[(T, c)]['R'] / q[(int(c), c)]['R']), 100 * (1 - r['unlimited'][f'd|{int(c)}']['E0'] / r['unlimited'][f'd|{T}']['E0'])))
num('LossTwoFourPi', next(h[3] for h in H2 if h[:3] == ('Pi', 2., 4)), '%.0f'); num('LossTwoFourPiPred', next(h[4] for h in H2 if h[:3] == ('Pi', 2., 4)), '%.0f')
num('HTwoN', len(H2), '%d'); num('HTwoMax', max(abs(h[3] - h[4]) for h in H2)); num('HTwoMed', np.median([abs(h[3] - h[4]) for h in H2])); sl = [h for h in H2 if h[0] != 'Pi']; num('HTwoServerMax', max(h[3] for h in sl), '%.0f'); num('HTwoServerMin', min(h[3] for h in sl), '%.0f'); num('HTwoPiMax', max(h[3] for h in H2 if h[0] == 'Pi'), '%.0f')
num('HTwoSlowerCells', sum(h[3] > 0 for h in H2), '%d')
RES['H2'] = H2

from advice import advice
z = advice([P + f'grid_{k}.jsonl' for k in ('q4km', 'q40', 'q80', 'llama1b')] + sorted(glob.glob(DATA + '/server/*/*_omp_grid_qb_*.jsonl'))); assert z['best_above'] == 0 and z['formula_worst'] == 0
assert z['measured_right'] == z['measured_n']; num('AdviceMeas', z['measured_n'], '%d'); num('AdviceN', z['n'], '%d'); num('AdviceBelow', z['best_below'], '%d'); num('AdviceCeil', z['ceil_worst'], '%.0f'); RES['advice'] = {k: float(v) for k, v in z.items()}

# ---------- 3. T = c (H4)
eq = [x for r in [GRID] + list(RUNS.values()) for x in r['cells'] if defaults(x) and x['c'] == x['T']]
num('EqN', len(eq), '%d'); num('EqMed', np.median([x['err'] for x in eq])); num('EqWorstAbs', -min(x['err'] for x in eq)); num('EqThrMax', 100 * max(x['throttled'] for x in eq), '%.0f')

# ---------- 4. period and slice (H11, H12)
def tune(group, where, f, reg=True):
    for x in under(score(f)): TU.append((group, where, reg, x))
tune('Pi', pi, P + 'tune_q4km.jsonl')
tune('Pi', pi + ' ', P + 'tune_q40.jsonl', False)
for i in sorted(MACH):
    for f in glob.glob(f'{DATA}/server/{i}/*_tune_qb_*.jsonl'): tune('Arm' if 'Neo' in MACH[i][0] else 'x86', i, f, MACH[i][1] == 4 and '_omp_' in f)
X = np.array([t[3]['T'] * t[3]['slice'] / (t[3]['c'] * t[3]['period']) for t in TU]); L = np.array([-t[3]['err'] for t in TU]); B = np.array([loss_bound(t[3]) for t in TU]); reg = np.array([t[2] for t in TU])
num('TuneN', len(TU), '%d'); num('TuneRuns', len({t[1] for t in TU}), '%d'); num('LossSmallX', np.median(L[X <= .1001])); num('LossBigX', np.median(L[X >= .999]), '%.0f'); num('LossMax', L.max(), '%.0f'); num('OverBoundTune', (L - B > 3).sum(), '%d'); num('OverBoundMax', (L - B).max())
allc = [x for r in nl for x in r[4]] + [t[3] for t in TU]
ex = np.array([-x['err'] - loss_bound(x) for x in allc]); num('BoundN', len(ex), '%d'); num('BoundMiss', (ex > 3).sum(), '%d'); num('BoundMissMax', ex.max()); num('BoundMissOne', (ex > 1).sum(), '%d'); num('BoundInform', sum(loss_bound(x) < 100 for x in allc), '%d'); num('AboveUpper', sum(x['err'] > 3 for x in allc), '%d')
z = sorted([(-x['err'] - loss_bound(x), x['T']) for x in allc if -x['err'] - loss_bound(x) > 3], reverse=True); assert [q[1] for q in z[:2]] == [1, 1] and z[1][0] > 20 > z[2][0]   # two single threads with spinning helpers
num('BoundMissRest', len(z) - 2, '%d'); num('BoundMissNoTick', sum(-x['err'] - loss_bound(dict(x, J=0)) > 3 for x in allc), '%d'); num('BoundMissRestMax', z[2][0])
RES['bound_misses'] = [(x['T'], x['c'], x['period'], x['slice'], -x['err'], loss_bound(x)) for x in allc if -x['err'] - loss_bound(x) > 3]
i4 = lambda s: [t[3] for t in TU if t[2] and s in MACH.get(t[1], (' ',))[0] and t[3]['T'] == 4 and t[3]['period'] == 5000 and t[3]['slice'] == 5000]
for s, w in (('EPYC', 'Amd'), ('Neoverse', 'Arm')):
    v = i4(s); num('Short%sLoss' % w, np.mean([-x['err'] for x in v]), '%.0f'); num('Short%sE' % w, np.mean([x['E_ratio'] for x in v])); num('Short%sD' % w, np.mean([x['D'] for x in v]), '%.2f')

# ---------- 5. burst
if os.path.exists(P + 'burst_q4km.jsonl'):
    b = {(x['T'], x['period'], x['burst']): x for x in score(P + 'burst_q4km.jsonl')['cells']}
    v = [100 * (b[(T, p, B_)]['R'] / b[(T, p, 0)]['R'] - 1) for T in (2, 3, 4) for p in (20000, 100000) for B_ in (int(2 * p * .5), 2 * p) if (T, p, B_) in b]; num('BurstLo', min(v)); num('BurstHi', max(v)); num('BurstN', len(v), '%d')

# ---------- 6. containers
C, dk, DR = defaultdict(list), [], defaultdict(list)
for f in sorted(glob.glob(DATA + '/server/*/out_docker_*.jsonl')):
    i = os.path.basename(os.path.dirname(f)); g = defaultdict(list)
    for l in open(f): d = json.loads(l); g[(d['kind'], d['asked'] == 0, d['T'], d['limit'])].append(d)
    med = lambda k, fn: st.median(map(fn, g[k])); e = defaultdict(list)
    for k in g:
        if k[1] and k[3] is None: DR[(k[0], MACH[i][0])].append(k[2])
        if k[1] or not k[3] or k[3] >= k[2]: continue
        b = (k[0], False, k[2], None); r0 = med(b, lambda d: d['n'] / d['wall']); pr = min(r0, k[3] / med(b, lambda d: d['usage'] / d['n'])); m = med(k, lambda d: d['n'] / d['wall']); e[k[0]].append(100 * (m / pr - 1)); C[k[0]].append((pr / r0, m / r0, MACH[i][0]))
    dk.append((MACH[i][0], e))
with open(OUT + '/tab_docker.tex', 'w', newline='\n') as f:
    for m, e in sorted(dk, key=lambda q: q[0]): f.write('%s & %.1f & %.1f & %.1f & %.1f \\\\\n' % (m, *[z for k in ('llama', 'torch') for z in (np.median(np.abs(e[k])), np.abs(e[k]).max())]))
num('DockerRuns', len(dk), '%d')
for k, w in (('llama', 'Llama'), ('torch', 'Torch')): v = [np.median(np.abs(e[k])) for _, e in dk]; num('Docker%sLo' % w, min(v)); num('Docker%sHi' % w, max(v)); num('Docker%sWorst' % w, max(np.abs(e[k]).max() for _, e in dk))
RES['default_threads'] = {str(k): sorted(set(v)) for k, v in DR.items()}

# ---------- 6b. spinning time decides the form of the loss (H15), paired baseline (H14)
SP = {}
for i in sorted(MACH):
    for w in ('spindefault', 'spin0', 'spininfinite'):
        for f in glob.glob(f'{DATA}/server/{i}/out_{w}_s*.jsonl'): SP[(i, w)] = score(f)
for w in ('default', 'sleep', 'forever'):
    if os.path.exists(P + f'spin_{w}.jsonl'): SP[(pi, {'default': 'spindefault', 'sleep': 'spin0', 'forever': 'spininfinite'}[w])] = score(P + f'spin_{w}.jsonl')
nm = {i: MACH[i][0] if i in MACH else i for i, _ in SP}; at = lambda i, w, p, s: next(x for x in SP[(i, w)]['cells'] if (x['T'], x['period'], x['slice']) == (4, p, s))
with open(OUT + '/tab_spin.tex', 'w', newline='\n') as f:
    for i in sorted(nm, key=lambda k: (nm[k] == pi, nm[k])):
        f.write(nm[i])
        for w in ('spindefault', 'spin0', 'spininfinite'): x = at(i, w, 20000, 20000); f.write(' & %.2f & %.2f & %s' % (x['E_ratio'], x['D'], ('%.0f' % -x['err']).replace('-', '$-$')))
        f.write(' \\\\\n')
sp = lambda w, ps: [at(i, w, *q) for i in nm for q in ps]; short = ((5000, 5000), (10000, 20000), (20000, 20000))
z = sp('spin0', short); num('SleepELo', min(x['E_ratio'] for x in z), '%.2f'); num('SleepEHi', max(x['E_ratio'] for x in z), '%.2f')
z = sp('spininfinite', short); num('ForeverDLo', 100 * min(x['D'] for x in z), '%.0f'); num('ForeverEHi', max(x['E_ratio'] for x in z), '%.0f')
rel = lambda p, s: [at(i, 'spin0', p, s)['R'] / at(i, 'spindefault', p, s)['R'] for i in nm]
for n, q in (('Def', (100000, 5000)), ('Long', (20000, 20000))): z = rel(*q); num('Sleep' + n + 'Lo', min(z), '%.2f'); num('Sleep' + n + 'Hi', max(z), '%.2f')
z = [SP[(i, 'spin0')]['unlimited']['d|4']['R0'] / SP[(i, 'spindefault')]['unlimited']['d|4']['R0'] for i in nm]; num('SleepFreeLo', min(z), '%.2f'); num('SleepFreeHi', max(z), '%.2f')
PR = []
for f in [f for i in sorted(MACH) for f in glob.glob(f'{DATA}/server/{i}/out_pair_s*.jsonl')] + glob.glob(P + 'pair_q4km.jsonl'):
    g = defaultdict(list); prev = None; J = 1000 if 'server' in f else 4000
    for l in open(f):
        if not l.startswith('{'): continue
        d = json.loads(l)
        if d['quota'] == 'max': prev = d; continue
        assert prev and prev['T'] == d['T']; c = int(d['quota']) / d['period']; g[(d['T'], c, d['period'], d['slice'])].append(100 * (d['n'] / d['wall'] / min(prev['n'] / prev['wall'], c * prev['n'] / prev['usage']) - 1)); prev = None
    for k, v in g.items(): PR.append(-st.median(v) - loss_bound(dict(T=k[0], c=k[1], period=k[2], slice=k[3], J=J)))
num('PairN', len(PR), '%d'); num('PairMiss', sum(x > 1 for x in PR), '%d'); num('PairMax', max(PR)); num('PairRuns', len(PR) // 12, '%d')

# ---------- 6c. ten rounds back to back (H16)
def e4(f):
    g = defaultdict(list)
    for d in S.load([f]):
        if d['mode'] == 'd' and d['T'] == 4 and d['quota'] == 'max': g[d['block']].append(1e3 * d['usage'] / d['n'])
    return [st.median(v) for v in g.values()]
BB = {n: e4(P + f'paired_{n}.jsonl') for n in ('default', 'sleep', 'forever', 'active', 'q40')}
num('BackDef', st.median(BB['default']), '%.0f'); num('BackSleep', st.median(BB['sleep']), '%.0f'); num('BackDev', max(abs(100 * (x / st.median(v) - 1)) for v in BB.values() for x in v))
z = [st.median(e4(P + f + '.jsonl')) for f in ('grid_q4km', 'tune_q4km', 'paired_default')]; num('BackLoss', 100 * (1 - (lambda q: q[(4, 2.)] / q[(2, 2.)])({(x['T'], x['c']): x['R'] for x in score(P + 'paired_default.jsonl')['cells']})), '%.0f'); num('AcrossLo', min(z), '%.0f'); num('AcrossHi', max(z), '%.0f'); RES['E0_4_sets'] = z

# ---------- 7. neighbour and pinning
nb, pin, crowd = [], [], []
for d in sorted(glob.glob(DATA + '/server/5*')):
    i = os.path.basename(d); a = glob.glob(d + '/*_alone_s*.jsonl')
    if not a: continue
    A, Bn = score(a[0]), score(glob.glob(d + '/*_neigh_s*.jsonl')[0]); q = {(x['T'], x['c']): x for x in A['cells']}; e1, e2 = [], []
    for x in under(Bn):
        u0 = A['unlimited'][f"d|{x['T']}"]; e = (abs(x['err']), abs(100 * (x['R'] / min(u0['R0'], x['c'] / u0['E0']) - 1)))
        if x['T'] < 4: e1.append(e[0]); e2.append(e[1])
    crowd.append(100 * (1 - Bn['unlimited']['d|4']['R0'] / A['unlimited']['d|4']['R0'])); nb.append((MACH[i][0], max(Bn['unlimited'][f'd|{T}']['E0'] / A['unlimited'][f'd|{T}']['E0'] for T in (1, 2, 3)), np.median(e2), np.median(e1), max(e1)))
    for c, s in ((1, '0'), (2, '0-1'), (3, '0-2')):
        z = score(glob.glob(d + f'/*_cpuset{s}_s*.jsonl')[0])['unlimited']
        for T in range(c, 5): pin.append((T > c, 100 * (z[f'd|{T}']['R0'] / q[(T, float(c))]['R'] - 1), T, c, MACH[i][0]))
with open(OUT + '/tab_neigh.tex', 'w', newline='\n') as f:
    for r in sorted(nb, key=lambda q: q[0]): f.write('%s & %.2f & %.1f & %.1f & %.1f \\\\\n' % r)
num('NeighRuns', len(nb), '%d'); num('NeighAloneLo', min(r[2] for r in nb)); num('NeighAloneHi', max(r[2] for r in nb)); num('NeighBesideLo', min(r[3] for r in nb)); num('NeighBesideHi', max(r[3] for r in nb)); num('NeighBesideWorst', max(r[4] for r in nb)); num('CrowdLo', min(crowd), '%.0f'); num('CrowdHi', max(crowd), '%.0f')
pe = [p[1] for p in pin if not p[0]]; po = [p[1] for p in pin if p[0]]; num('PinEqLoAbs', -min(pe)); num('PinEqSlower', sum(v < 0 for v in pe), '%d'); num('PinEqN', len(pe), '%d'); num('PinEqHi', max(pe)); num('PinOverLo', -max(po), '%.0f'); num('PinOverHi', -min(po), '%.0f'); num('PinOverN', len(po), '%d'); num('PinOverSlower', sum(v < 0 for v in po), '%d'); num('PinOverMed', -np.median(po), '%.0f')

# ---------- 8. pauses without a limit
DU = {}
for f in [DATA + '/laptop/duty_full.jsonl'] + sorted(glob.glob(DATA + '/server/*/out_duty*.jsonl')):
    g = defaultdict(list)
    for l in open(f): d = json.loads(l); g[(d['T'], d['period_ms'], d['on_ms'])].append(d['us_per_step'])
    m = {k: st.median(v) for k, v in g.items()}; DU['laptop' if 'laptop' in f else MACH[os.path.basename(os.path.dirname(f))][0] + ' ' + f[-9:-6]] = {k: m[k] / m[(k[0], 0, 0)] for k in m if k[1]}
reg13 = lambda r: np.median([v for k, v in r.items() if k[0] >= 3 and k[1] == 100 and k[2] <= 50])
num('PauseLap', reg13(DU['laptop']), '%.2f'); sr = [reg13(v) for k, v in DU.items() if k != 'laptop']; num('PauseServLo', min(sr), '%.3f'); num('PauseServHi', max(sr), '%.3f'); num('PauseServWorst', max(max(v.values()) for k, v in DU.items() if k != 'laptop'), '%.2f'); num('PauseLapOne', DU['laptop'][(1, 100, 25)], '%.2f'); num('PauseLapLong', max(v for k, v in DU['laptop'].items() if k[1] == 500), '%.2f')
for m, w in (('n2000', 'None'), ('c2000', 'Barrier')): r = score(DATA + '/laptop/lap_fj.jsonl', m); num('LapFj' + w, np.median([-x['err'] for x in under(r)]), '%.0f'); num('LapFjE' + w, np.median([x['E_ratio'] for x in under(r)]))
nb_err = [x['err'] for f in glob.glob(DATA + '/server/*/*_omp_small_fj_*.jsonl') for x in under(score(f, 'n2000'))]; num('NoBarrierServer', max(map(abs, nb_err)))

# ---------- 9. traces: share of CPU time spent with part of the team stopped, and the measured charge in the same run
TR = {}
for i in sorted(MACH):
    p = f'{DATA}/server/{i}/trace_summary.txt'
    if not os.path.exists(p): continue
    z = tarfile.open(glob.glob(f'{DATA}/server/{i}/*.tar')[0]); cells = {d['id']: d for d in map(json.loads, z.extractfile(next(n for n in z.getnames() if n.endswith('cells.jsonl'))))}
    s = {l.split()[0]: float(l.split('|')[1].split()[1]) for l in open(p) if l.startswith('trace')}; g = defaultdict(list)
    for k, d in cells.items(): g[(d['T'], d['quota'], d['period'], d['slice'])].append((s[k], d['usage'] / d['n'], d['usage'] / d['wall'] * d['period'] / (int(d['quota']) if d['quota'] != 'max' else 1e12)))
    for k, v in g.items():
        if k[1] == 'max': continue
        e0 = st.median(x[1] for x in g[(k[0], 'max', 100000, 5000)]); m = [st.median(c) for c in zip(*v)]
        TR[(MACH[i][0], i, k[0], int(k[1]) / k[2], k[2], k[3])] = dict(stopped=m[0], E_ratio=m[1] / e0, D=m[2])
for f in ('trace_q4km', 'trace_q40'):
    cells = [json.loads(l) for l in open(P + f + '/cells.jsonl')]; s = {l.split()[0]: float(l.split('|')[1].split()[1]) for l in open(P + f + '/summary.txt') if l.startswith('trace')}; g = defaultdict(list)
    for d in cells: g[(d['T'], d['quota'], d['period'], d['slice'])].append((s[d['id']], d['usage'] / d['n'], d['usage'] / d['wall'] * d['period'] / (int(d['quota']) if d['quota'] != 'max' else 1e12)))
    for k, v in g.items():
        if k[1] != 'max': e0 = st.median(x[1] for x in g[(k[0], 'max', 100000, 5000)]); m = [st.median(c) for c in zip(*v)]; TR[(pi, f, k[0], int(k[1]) / k[2], k[2], k[3])] = dict(stopped=m[0], E_ratio=m[1] / e0, D=m[2])
RES['traces'] = {' '.join(map(str, k)): v for k, v in TR.items()}
def tr(i, P_, s): return next(v for k, v in TR.items() if k[1] == i and k[2] == 4 and k[3] == 2 and k[4:] == (P_, s))
amd = next(k[1] for k in TR if 'EPYC' in k[0])
for (P_, s), w in {(100000, 5000): 'Def', (20000, 20000): 'Mid', (5000, 5000): 'Short'}.items(): num('Trace' + w, tr(amd, P_, s)['stopped'], '%.0f'); num('Trace%sE' % w, tr(amd, P_, s)['E_ratio']); num('Trace%sMax' % w, 1 / (1 - tr(amd, P_, s)['stopped'] / 100))
q = [(1 / (1 - v['stopped'] / 100), v['E_ratio']) for v in TR.values()]; num('TraceN', len(q), '%d'); num('TraceAbove', sum(e > 1.05 * m for m, e in q), '%d')

# ---------- 10. H3 as restated: with slices as large as the quota, D < 0.95 and E within 10 percent
for s, w in (('EPYC', 'Amd'), ('Neoverse', 'Arm'), ('Pi', 'Pi')):
    v = [x for g_, i, r_, x in TU if r_ and (i == pi if s == 'Pi' else s in MACH.get(i, (' ',))[0]) and x['T'] * x['slice'] / (x['c'] * x['period']) >= .999]
    num('Hthree%sN' % w, len(v), '%d'); num('Hthree%sOK' % w, sum(x['D'] < .95 and abs(x['E_ratio'] - 1) <= .1 for x in v), '%d')

RES['numbers'] = N; json.dump(RES, open(OUT + '/results.json', 'w'), indent=1, default=float)
open(OUT + '/numbers.tex', 'w', newline='\n').write('% made by analysis/paper.py\n' + ''.join('\\newcommand{\\%s}{%s}\n' % kv for kv in N.items()))
if __name__ == '__main__' and '--nofig' not in sys.argv:
    sys.path.insert(0, ROOT + '/analysis'); import figures; figures.draw(OUT, TR, SC, TU, C, DU, GRID, MACH, DATA, loss_bound)
