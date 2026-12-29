"""Write randomised, blocked cell lists. usage: cells.py <set> <blocks> <seed> <ncpu> <out>"""
import random, sys
kind, blocks, seed, ncpu, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
MODES = sys.argv[6].split(',') if len(sys.argv) > 6 else ['d']   # e.g. d | p | m0,m1 | c100,i1000,t64
R = random.Random(seed); S = 2.5
def row(T, c, P=100000, b=0, s=5000, mode='d', secs=S):
    q = 'max' if c is None else str(int(round(c * P)))
    return (T, q, P, b, s, mode, secs)
Ts = [1, 2] if ncpu == 2 else [1, 2, 3, 4] if ncpu == 4 else [1, 2, 3, 4, 6, 8]
def grid(mode):
    cs = [0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4] if ncpu <= 4 else [1, 1.5, 2, 3, 4, 6, 8]
    return [row(T, c, mode=mode) for T in Ts for c in cs if c <= T] + [row(T, None, mode=mode) for T in Ts for _ in (0, 1)]
C0, TT = (2, (2, 3, 4)) if ncpu > 2 else (1, (1, 2))   # limit and team sizes of the settings tests
def tune():
    r = [row(T, C0, P, 0, s) for T in TT for P in (5000, 10000, 20000, 50000, 100000, 200000, 500000) for s in (1000, 5000, 20000) if s <= C0 * P]
    return r + [row(T, None) for T in TT]
def burst():
    return [row(T, C0, P, int(f * C0 * P), 5000) for T in TT for P in (20000, 100000) for f in (0, .5, 1)] + [row(T, None) for T in TT]
def small():
    return [row(T, c) for T in Ts for c in (0.5, 1, 2, 3) if c <= T] + [row(T, None) for T in Ts]
def trace():
    N = Ts[-1]; S5 = [(100000, 1000), (100000, 5000), (100000, 20000), (20000, 5000), (20000, 20000), (5000, 5000)]
    return [row(N, None), row(N, .5)] + ([row(3, None), row(3, .5)] if ncpu > 2 else []) + [row(N, C0, P, 0, s) for P, s in S5]
def long():
    return [row(T, C0, 500000, 0, s, secs=20.) for T in TT for s in (1000, 5000, 20000)] + [row(T, None, secs=5.) for T in TT for _ in (0, 1)]
def spin():
    return [row(T, C0, P, 0, s) for T in TT[1:] for P, s in [(5000, 5000), (10000, 20000), (20000, 20000), (20000, 5000), (100000, 5000)]] + [row(T, None) for T in TT[1:] for _ in (0, 1)]
def pair():   # settings with a small allowed loss; main loop puts an unlimited run right before each
    return [row(T, C0, P, 0, s, secs=5.) for T in TT[1:] for P, s in [(500000, 1000), (500000, 5000), (200000, 1000), (200000, 5000), (100000, 1000), (100000, 5000)]]
cells = {'spin': spin, 'pair': pair, 'grid': lambda: grid('d'), 'prefill': lambda: grid('p'), 'tune': tune, 'burst': burst, 'small': small, 'trace': trace, 'long': long, 'free': lambda: [row(T, None) for T in Ts]}[kind]()
cells = [r[:5] + (m,) + r[6:] for m in MODES for r in cells] if kind != 'prefill' else cells
with open(out, 'w', newline='\n') as f:
    for b in range(blocks):
        L = list(cells); R.shuffle(L)
        if kind == 'pair': L = [q for r in L for q in ((r[0], 'max', 100000, 0, 5000) + r[5:], r)]
        for i, r in enumerate(L):
            f.write(f'{kind}.b{b}.{i} ' + ' '.join(map(str, r)) + '\n')
print(kind, len(cells), 'cells per block', blocks * len(cells), 'total', round(blocks * len(cells) * 3.1 / 60, 1), 'min')
