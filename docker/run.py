"""Shuffled blocks of containers. usage: run.py <blocks> <seed> <model.gguf> <out.jsonl>"""
import json, os, random, subprocess, sys
blocks, seed, model, out = int(sys.argv[1]), int(sys.argv[2]), os.path.abspath(sys.argv[3]), sys.argv[4]
N = os.cpu_count(); R = random.Random(seed)
cells = [(k, T, c) for k in ('llama', 'torch') for T in list(range(1, N + 1)) + [0] for c in list(range(1, N)) + [None] if c is None or T == 0 or c <= T]
with open(out, 'w', buffering=1) as f:
    for b in range(blocks):
        L = list(cells); R.shuffle(L)
        for k, T, c in L:
            p = subprocess.run(['docker', 'run', '--rm', '-v', model + ':/m.gguf:ro'] + ([f'--cpus={c}'] if c else []) + ['ql', 'python', '/inside.py', k, str(T)], capture_output=True, text=True)
            try: d = json.loads(p.stdout.strip().splitlines()[-1])
            except Exception: d = {'kind': k, 'asked': T, 'err': p.stderr[-300:]}
            d.update(block=b, limit=c); f.write(json.dumps(d) + '\n')
