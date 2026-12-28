"""One cell inside a container. usage: inside.py llama|torch <threads, 0 = the program's default>"""
import json, os, subprocess, sys, time
kind, T = sys.argv[1], int(sys.argv[2])
usage = lambda: int(open('/sys/fs/cgroup/cpu.stat').readline().split()[1]) / 1e6
throttled = lambda: int([l for l in open('/sys/fs/cgroup/cpu.stat') if l.startswith('nr_throttled')][0].split()[1])
out = {'kind': kind, 'asked': T, 'cpu_max': open('/sys/fs/cgroup/cpu.max').read().strip()}
if kind == 'llama':      # two lengths; the difference removes loading and warm-up
    res = []
    for n in (16, 112):
        u = usage(); p = subprocess.run(['llama-bench', '-m', '/m.gguf', '-p', '0', '-n', str(n), '-r', '1', '-o', 'json'] + (['-t', str(T)] if T else []), capture_output=True, text=True)
        j = json.loads(p.stdout)[0]; res.append((usage() - u, j['samples_ns'][0] / 1e9, j['n_threads']))
    out.update(T=res[0][2], n=96, wall=res[1][1] - res[0][1], usage=res[1][0] - res[0][0])
else:
    import torch, torchvision
    if T: torch.set_num_threads(T)
    m = torchvision.models.resnet50(weights=None).eval(); x = torch.randn(1, 3, 224, 224)
    with torch.inference_mode():
        t = time.monotonic()
        while time.monotonic() - t < 1: m(x)
        u, t, n = usage(), time.monotonic(), 0
        while time.monotonic() - t < 4: m(x); n += 1
        w, u = time.monotonic() - t, usage() - u
    out.update(T=torch.get_num_threads(), n=n, wall=w, usage=u)
out['throttled'] = throttled(); print(json.dumps(out))
