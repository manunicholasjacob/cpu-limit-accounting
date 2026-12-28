"""ONNX Runtime version of the measuring tool. Same cell lines; the mode field picks the model file index.
usage: ortb.py <comma-separated .onnx files> <cgroup> [spin|nospin]"""
import json, sys, time
import numpy as np, onnxruntime as ort
files, G = sys.argv[1].split(','), sys.argv[2]; spin = (sys.argv[3:] or ['spin'])[0] != 'nospin'
def put(p, v):
    with open(p, 'w') as f: f.write(str(v))
def stat():
    return {k: int(v) for k, v in (l.split() for l in open(G + '/cpu.stat'))}
S = {}
def sess(i, T):
    if (i, T) not in S:
        S.clear()  # one live session, so no other pool can spin
        o = ort.SessionOptions(); o.intra_op_num_threads = T; o.inter_op_num_threads = 1
        o.add_session_config_entry('session.intra_op.allow_spinning', '1' if spin else '0')
        s = ort.InferenceSession(files[i], o, providers=['CPUExecutionProvider']); x = s.get_inputs()[0]
        shp = [d if isinstance(d, int) else 1 for d in x.shape]
        t = {'tensor(float)': np.float32, 'tensor(uint8)': np.uint8, 'tensor(int64)': np.int64}[x.type]
        S[(i, T)] = (s, {x.name: (np.random.default_rng(0).random(shp) * (1 if t == np.float32 else 200)).astype(t)})
    return S[(i, T)]
for line in sys.stdin:
    p = line.split()
    if len(p) != 8: continue
    id_, T, q, P, b, sl, mode, secs = p; T = int(T); i = int(mode[1:])
    put(G + '/cpu.max', 'max 100000'); s, x = sess(i, T)
    put(G + '/cpu.max.burst', 0); put(G + '/cpu.max', q + ' ' + P)
    if int(b): put(G + '/cpu.max.burst', b)
    put('/proc/sys/kernel/sched_cfs_bandwidth_slice_us', sl)
    w = time.monotonic()
    while time.monotonic() - w < 0.4: s.run(None, x)
    a = stat(); t0 = t1 = time.monotonic(); lat = []
    while t1 - t0 < float(secs) or len(lat) < 12:
        s.run(None, x); t = time.monotonic(); lat.append(round((t - t1) * 1e3, 3)); t1 = t
    z = stat(); d = {k: z[k] - a[k] for k in z}
    print(json.dumps(dict(id=id_, T=T, quota=q, period=int(P), burst=int(b), slice=int(sl), mode=mode, n=len(lat), wall=round(t1 - t0, 6), usage=d['usage_usec'] * 1e-6, periods=d.get('nr_periods', 0), throttled=d.get('nr_throttled', 0), throttled_s=d.get('throttled_usec', 0) * 1e-6, lat=lat)), flush=True)
put(G + '/cpu.max', 'max 100000'); put('/proc/sys/kernel/sched_cfs_bandwidth_slice_us', 5000)
