import sys,json,glob,re,statistics as st
from collections import defaultdict
sys.path.insert(0,'scripts'); import summary as S
D='data/server/'
def rows(f): return [json.loads(l) for l in open(f) if l.startswith('{')]
def h14(f,J):
    r=rows(f); g=defaultdict(list); prev=None
    for d in r:
        if d['quota']=='max': prev=d; continue
        if prev is None or prev['T']!=d['T']: raise SystemExit('pairing broken')
        e0=prev['usage']/prev['n']; r0=prev['n']/prev['wall']; c=int(d['quota'])/d['period']
        g[(d['T'],c,d['period'],d['slice'])].append(100*(d['n']/d['wall']/min(r0,c/e0)-1)); prev=None
    o=[]
    for k,v in g.items():
        b=100*min(1,(k[0]-1)*(k[3]+J)/(k[1]*k[2])); o.append((-st.median(v)-b,k,round(st.median(v),1),round(b,1),len(v)))
    return sorted(o,reverse=True)
for f in sys.argv[1:] or sorted(glob.glob(D+'*/out_pair*.jsonl')):
    i=re.search(r'server/(\d+)',f.replace('\\','/')); J=4000; m='Pi'
    if i:
        t=open(glob.glob(D+i[1]+'/*machine*')[0]).read(); m=re.search(r'Model name:\s*(.+)',t)[1]; h=re.search(r'CONFIG_HZ=(\d+)',t); J=1e6/int(h[1]) if h else 4000; m+=' HZ='+(h[1] if h else '?')
    o=h14(f,J); print(m,'cells',len(o),'over 1 pt:',sum(x[0]>1 for x in o),'without J:',sum(x[0]>1 for x in h14(f,0)),'| worst',[(round(x[0],1),)+x[1:4] for x in o[:3]])
print()
for f in sorted(glob.glob(D+'*/out_spin*.jsonl')) if not sys.argv[1:] else []:
    i=re.search(r'server.(\d+)',f)[1]; m=re.search(r'Model name:\s*(.+)',open(glob.glob(D+i+'/*machine*')[0]).read())[1][:22]
    s=S.score(S.load([f])); print(m,re.search(r'out_(spin\w+?)_s',f)[1],{(x['period']//1000,x['slice']//1000):(round(x['E_ratio'],2),round(x['D'],2),round(x['err'])) for x in s['cells'] if x['T']==4})
