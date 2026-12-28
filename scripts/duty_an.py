"""H13. usage: duty_an.py <file.jsonl> [...]"""
import json, sys, statistics as st
from collections import defaultdict
for f in sys.argv[1:]:
    g = defaultdict(list)
    for l in open(f): d = json.loads(l); g[(d['T'], d['period_ms'], d['on_ms'])].append(d['us_per_step'])
    m = {k: st.median(v) for k, v in g.items()}; r = {k: m[k] / m[(k[0], 0, 0)] for k in m if k[1]}
    h = [v for k, v in r.items() if k[0] >= 3 and k[1] == 100 and k[2] <= 50]
    print(f.split('/')[-1], 'reps', max(map(len, g.values())), 'H13 median %.3f (n=%d) | all pauses: median %.3f max %.3f' % (st.median(h), len(h), st.median(r.values()), max(r.values())))
