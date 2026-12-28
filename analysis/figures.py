"""Figures of the paper. Called by paper.py."""
import gzip, io, json, re, tarfile, glob
import numpy as np, matplotlib
matplotlib.use('pdf'); import matplotlib.pyplot as plt
B, O, A, INK, SOFT, GRID = '#257de0', '#f47230', '#00b894', '#191919', '#666666', '#dddddd'
plt.rcParams.update({'font.family': 'serif', 'font.serif': ['Times New Roman', 'Nimbus Roman', 'DejaVu Serif'], 'mathtext.fontset': 'stix', 'font.size': 8, 'axes.edgecolor': SOFT, 'axes.linewidth': .6, 'axes.labelcolor': INK, 'text.color': INK,
    'xtick.color': SOFT, 'ytick.color': SOFT, 'xtick.major.width': .6, 'ytick.major.width': .6, 'axes.spines.top': False, 'axes.spines.right': False, 'legend.frameon': False, 'legend.fontsize': 7.5, 'pdf.fonttype': 42, 'savefig.bbox': 'tight', 'savefig.pad_inches': .02})
W = 3.45
def ax1(h, w=W): f, a = plt.subplots(figsize=(w, h)); a.grid(color=GRID, lw=.5); a.set_axisbelow(True); return f, a
def save(f, out, n): f.savefig(f'{out}/fig_{n}.pdf', metadata={'CreationDate': None, 'Creator': None, 'Producer': None}); f.savefig(f'{out}/fig_{n}.png', dpi=170); plt.close(f)

def threads(out, G):
    f, a = ax1(2.25); u = G['unlimited']; T = [1, 2, 3, 4]; c = {(x['T'], x['c']): x for x in G['cells']}
    a.plot(T, [u[f'd|{t}']['R0'] for t in T], '-o', color=SOFT, lw=1.6, ms=5)
    for lim, col, m in ((2., B, 's'), (1., O, '^')):
        t = [t for t in T if t >= lim]; a.plot(t, [c[(k, lim)]['R'] for k in t], '-' + m, color=col, lw=1.6, ms=5)
        a.plot(t, [c[(k, lim)]['pred'] for k in t], 'o', mfc='none', mec=INK, mew=.8, ms=9, label='predicted from the unlimited run' if lim == 2 else None)
    a.text(4.16, u['d|4']['R0'], 'no limit', va='center'); a.text(4.16, c[(4, 2.)]['R'], '2 cores', va='center'); a.text(4.16, c[(4, 1.)]['R'], '1 core', va='center')
    a.set(xticks=T, xlabel='Threads', ylabel='Tokens per second', ylim=(0, 30), xlim=(.85, 4.6)); a.legend(loc='upper left', bbox_to_anchor=(0, 1.02), handletextpad=.3); save(f, out, 'threads')

def scatter(out, SC):
    f, a = ax1(2.9); a.plot([0, 1], [0, 1], color=SOFT, lw=.9)
    for g, col, m, l in (('laptop', SOFT, 'X', 'laptop'), ('Arm', O, '^', 'Arm servers'), ('x86', A, 'D', 'x86 servers'), ('pi', B, 'o', 'Raspberry Pi 5')):
        s = [q for q in SC if (q[0] if q[0] != 'server' else 'Arm' if 'Neo' in q[1] else 'x86') == g]; a.scatter([q[4] for q in s], [q[5] for q in s], s=20, c=col, marker=m, edgecolors='white', linewidths=.4, label=l, zorder=3)
    a.set(xlabel='Predicted speed (share of the unlimited speed)', ylabel='Measured speed (same share)', xlim=(0, 1), ylim=(0, 1)); a.set_aspect('equal'); h, l = a.get_legend_handles_labels(); a.legend(h[::-1], l[::-1], loc='upper left', handletextpad=.2); save(f, out, 'default')

def bound(out, TU, lb):
    f, a = ax1(2.7); a.plot([0, 100], [0, 100], color=SOFT, lw=.9); a.text(63, 69, 'worst case, Eq. (4)', rotation=38, color=SOFT, ha='center', va='center', fontsize=7.5)
    for g, col, m, l in (('Arm', O, '^', 'Arm servers'), ('x86', A, 'D', 'x86 servers'), ('Pi', B, 'o', 'Raspberry Pi 5')):
        s = [t[3] for t in TU if t[0] == g]; a.scatter([lb(x) for x in s], [-x['err'] for x in s], s=16, c=col, marker=m, edgecolors='white', linewidths=.4, label=l, zorder=3)
    a.set(xlabel='Largest loss the formula allows (%)', ylabel='Measured loss (%)', xlim=(-2, 102), ylim=(-14, 102)); a.legend(loc='upper left', handletextpad=.2); save(f, out, 'bound')

def pause(out, DU):
    f, a = ax1(2.1); on = [17, 25, 50, 75]; T = 4
    a.plot(on, [DU['laptop'][(T, 100, o)] for o in on], '-X', color=SOFT, lw=1.6, ms=6); a.text(17, DU['laptop'][(T, 100, 17)] + .13, 'laptop', ha='left')
    for k, v in DU.items():
        if k != 'laptop': a.plot(on, [v[(T, 100, o)] for o in on], '-^' if 'Neo' in k else '-D', color=O if 'Neo' in k else A, lw=1.2, ms=4)
    a.text(17, 1.1, 'four server runs', ha='left'); a.set(xlabel='Work per 100 ms period (ms), the rest is sleep', ylabel='CPU time per step,\nrelative to no pauses', ylim=(.8, 2.4), xticks=on); save(f, out, 'pause')

PAT = re.compile(r'\[(\d+)\].*?\s([\d.]+): sched_switch: prev_comm=(\S+) prev_pid=(\d+) .*? ==> next_comm=(\S+) next_pid=(\d+)')
def runs(tar, period, sl):
    z = tarfile.open(tar); names = z.getnames(); cells = [json.loads(l) for l in z.extractfile(next(n for n in names if n.endswith('cells.jsonl')))]
    d = next(d for d in cells if d['T'] == 4 and d['quota'] == str(2 * period) and d['period'] == period and d['slice'] == sl)
    on, busy, seg = {}, {}, {}
    for x in gzip.open(io.BytesIO(z.extractfile(next(n for n in names if n.endswith(d['id'] + '.trace.gz'))).read()), 'rt'):
        m = PAT.search(x)
        if not m: continue
        t = float(m[2])
        if m[5].startswith('qb'): on[int(m[6])] = t
        if m[3].startswith('qb') and int(m[4]) in on: p = int(m[4]); s = on.pop(p); seg.setdefault(p, []).append((s, t)); busy[p] = busy.get(p, 0) + t - s
    team = sorted(busy, key=busy.get)[-4:]; return {p: seg[p] for p in team}
def timeline(out, tar):
    f, ax = plt.subplots(2, 1, figsize=(W, 2.5), gridspec_kw={'hspace': .95})
    for a, (P, s) in zip(ax, ((100000, 5000), (20000, 20000))):
        seg = runs(tar, P, s); end = max(e for v in seg.values() for _, e in v); span = .2 if P == 100000 else .08; t0 = end - 1.2
        # start the window at the first restart of the whole team after t0
        st = sorted(b for v in seg.values() for b, _ in v if b > t0); t0 = next(b for b in st if not any(x < b - 1e-4 < y for v in seg.values() for x, y in v))
        ev = sorted({q for v in seg.values() for se in v for q in se if t0 <= q <= t0 + span} | {t0, t0 + span}); 
        for y, v in enumerate(seg.values()):
            for x0, x1 in zip(ev, ev[1:]):
                mid = (x0 + x1) / 2; live = [any(b <= mid < e for b, e in w) for w in seg.values()]
                if any(b <= mid < e for b, e in v): a.barh(y, (x1 - x0) * 1e3, left=(x0 - t0) * 1e3, height=.62, color=B if all(live) else O, linewidth=0)
        a.set(yticks=range(4), xlim=(0, span * 1e3), ylim=(-.6, 3.6)); a.set_yticklabels(['1', '2', '3', '4']); a.set_ylabel('Thread'); a.set_title('period %d ms, slice %d ms' % (P // 1000, s // 1000), fontsize=8, loc='left')
    ax[1].set_xlabel('Time (ms)'); h = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (B, O)]; f.legend(h, ['all four threads running', 'at least one thread stopped'], loc='upper center', ncol=2, bbox_to_anchor=(.5, 1.05), handlelength=1.1, columnspacing=1.2); save(f, out, 'timeline')

def ceiling(out, TR):
    f, a = ax1(2.3); x = np.linspace(0, 92, 200); a.plot(x, 1 / (1 - x / 100), color=SOFT, lw=.9); a.text(75, 6.3, 'all of that\ntime wasted', color=SOFT, ha='right', fontsize=7.5)
    for g, col, m, l in (('EPYC|Xeon', A, 'D', 'x86 servers'), ('Neo', O, '^', 'Arm servers'), ('Pi', B, 'o', 'Raspberry Pi 5')):
        s = [v for k, v in TR.items() if re.search(g, k[0])]; a.scatter([v['stopped'] for v in s], [v['E_ratio'] for v in s], s=20, c=col, marker=m, edgecolors='white', linewidths=.4, label=l, zorder=3)
    a.set(xlabel='CPU time spent while part of the team was stopped (%)', ylabel='CPU time per token,\nrelative to no limit', ylim=(0, 11), xlim=(-2, 95)); a.legend(loc='upper left', handletextpad=.2); save(f, out, 'ceiling')

def draw(out, TR, SC, TU, C, DU, G, MACH, DATA, lb):
    ceiling(out, TR); threads(out, G); scatter(out, SC); bound(out, TU, lb); pause(out, DU); timeline(out, glob.glob(DATA + '/server/52382671136/*.tar')[0])
