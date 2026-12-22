"""Rebuild CareMatch's long-stay signal and its time held-out evaluation."""
from __future__ import annotations
import argparse, bisect, collections, csv, hashlib, json, math
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.request import urlretrieve
import numpy as np

SOURCES = {
 'intakes': 'https://data.austintexas.gov/api/v3/views/wter-evkm/export.csv?accessType=DOWNLOAD',
 'outcomes': 'https://data.austintexas.gov/api/v3/views/9t4d-g238/export.csv?accessType=DOWNLOAD',
}
EPOCH = datetime(2013,10,1)
CUTOFF = datetime(2025,5,6)
TRAIN_YEARS = range(2017,2023)
AGE = ['under 6 months','6 to 11 months','1 to 6 years','7 years or older','unknown']
CONDITION = ['routine','medical support','other or unknown']
ROUTE = ['stray','owner surrender','other']
FEATURES = ['bias','cat'] + [f'age{i}' for i in (0,1,3,4)] + ['care1','care2','route1','route2'] + [f'cat_age{i}' for i in (0,1,3,4)] + ['cat_care1','cat_care2','cat_route1','cat_route2']


def time(val):
    # Socrata values encode Austin local wall time. In this source the offset
    # is not reliable around DST. The >30-day label uses local civil dates.
    try:
        if "/" in val:
            return datetime.strptime(val, "%m/%d/%Y %I:%M:%S %p")
        return datetime.fromisoformat(val[:19])
    except ValueError:
        return None


def age_bucket(raw):
    try:
        n, u = raw.strip().lower().split()
        months = float(n) * {'year':12,'month':1,'week':7/30.4375,'day':1/30.4375}[u.rstrip('s')]
        return 4 if months < 0 else (0 if months < 6 else (1 if months < 12 else (2 if months < 84 else 3)))
    except (ValueError,KeyError):
        return 4


def care_bucket(raw):
    if raw == 'Normal': return 0
    return 1 if raw in {'Injured','Sick','Medical','Med Attn','Med Urgent','Neonatal','Nursing','Pregnant','Parvo','Panleuk','Neurologic','Agonal','Congenital'} else 2


def route_bucket(raw):
    return 0 if raw=='Stray' else 1 if raw=='Owner Surrender' else 2


def cohort(paths):
    audit=collections.Counter()
    intakes=collections.defaultdict(dict)
    exits=collections.defaultdict(set)
    with open(paths['intakes'], encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            x=time(r['DateTime']); pet=r['Animal ID']; species=r['Animal Type']
            if not x or not pet or species not in ('Dog','Cat'): continue
            features=(species=='Cat',age_bucket(r['Age upon Intake']),care_bucket(r['Intake Condition']), route_bucket(r['Intake Type']))
            if x in intakes[pet] and intakes[pet][x] != (features, r['Intake Type']):
                intakes[pet][x]=None
            else:
                intakes[pet][x]=(features,r['Intake Type'])
    with open(paths['outcomes'],encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            t=time(r['DateTime']); pet=r['Animal ID']; outcome=r['Outcome Type']
            if t and pet in intakes and outcome and EPOCH<=t<CUTOFF: exits[pet].add((t,outcome))
    rows=[]
    for pet, events in intakes.items():
        xs=sorted(events); outcomes=sorted(exits[pet]); ts=[x[0] for x in outcomes]
        for i,start in enumerate(xs):
            rec=events[start]
            if rec is None: audit['ambiguous intake']+=1; continue
            if start.year < 2017 or start>=CUTOFF-timedelta(days=30) or rec[1] in {'Euthanasia Request','Wildlife','Public Assist'}:
                audit['outside cohort']+=1; continue
            j=bisect.bisect_left(ts,start)
            if j==len(ts) or (i+1 < len(xs) and ts[j]>=xs[i+1]):
                audit['no confirmed exit before next intake / cutoff']+=1; continue
            if (j+1<len(ts) and ts[j+1]==ts[j]) or (i>=1 and ts[j]==start):
                audit['ambiguous exit timing']+=1; continue
            duration=(ts[j].date()-start.date()).days
            rows.append((pet,start,*rec[0],int(duration>30),outcomes[j][1]))
    return rows, dict(audit)


def split(rows):
    # Chronological split purged of cross-window animal IDs. All stays from an
    # animal in the latest (test) window are absent from training/tuning.
    test=[r for r in rows if r[1].year>=2024]
    test_ids={r[0] for r in test}
    val=[r for r in rows if r[1].year==2023 and r[0] not in test_ids]
    held=test_ids | {r[0] for r in val}
    tr=[r for r in rows if r[1].year in TRAIN_YEARS and r[0] not in held]
    assert not ({r[0] for r in tr}&held)
    return tr,val,test


def matrix(rows):
    a=np.array([r[2:7] for r in rows],dtype=float)
    cat,age,care,route,_y=a.T
    inner=[age==i for i in (0,1,3,4)] + [care==1,care==2,route==1,route==2]
    X=np.column_stack([np.ones(len(a)),cat,*inner,*[cat*z for z in inner]])
    return X,_y


def sigmoid(x):
    return 1/(1+np.exp(-np.clip(x,-35,35)))


def fit(X,y,lam):
    b=np.zeros(X.shape[1]); reg=np.ones_like(b)*lam; reg[0]=0
    for _ in range(30):
        p=sigmoid(X@b)
        gradient=(X.T@(p-y))/len(y)+reg*b
        hessian=(X.T@((p*(1-p))[:,None]*X))/len(y)+np.diag(reg)
        step=np.linalg.solve(hessian+np.eye(len(b))*1e-9,gradient); b-=step
        if np.max(np.abs(step))<1e-8: break
    return b


def baseline(train,rows):
    stats=collections.Counter(); positive=collections.Counter()
    for row in train:
        k=row[2:4]; stats[k]+=1; positive[k]+=row[6]
    rate=sum(r[6] for r in train)/len(train)
    return np.array([(positive[r[2:4]]+30*rate)/(stats[r[2:4]]+30) for r in rows])


def brier(y,p):
    return float(np.mean((p-y)**2))


def metrics(y,p):
    v,c=np.unique(p,return_inverse=True)
    n=np.bincount(c); yes=np.bincount(c,weights=y); no=n-yes
    tp=np.cumsum(yes[::-1]); seen=np.cumsum(n[::-1]); auc=(sum(yes*(np.cumsum(no)-0.5*no))/sum(yes)/sum(no)) if min(sum(yes),sum(no)) else float('nan')
    frac=len(y)/5
    allocated=0.; correct=0.
    for ni, yi in zip(n[::-1],yes[::-1]):
        k=min(ni,frac-allocated)
        correct+=k*yi/ni; allocated+=k
        if allocated>=frac: break
    return dict(n=len(y), prevalence=float(np.mean(y)), mean_score=float(np.mean(p)), brier=brier(y,p), auroc=float(auc), average_precision=float(np.sum(yes[::-1]/sum(yes)*tp/seen)), top20_rate=float(correct/frac))


def interval_delta(rows,y,p,q):
    # Bootstrap animals rather than individual stays; interval is conditional
    # on the frozen fitted model and the observed test window, not portability.
    _,inv=np.unique([x[0] for x in rows],return_inverse=True)
    diffs=np.bincount(inv,weights=(p-y)**2-(q-y)**2)
    sizes=np.bincount(inv)
    rng=np.random.default_rng(42)
    draws=[]
    for _ in range(500):
        i=rng.integers(0,len(sizes),len(sizes)); draws.append(float(diffs[i].sum()/sizes[i].sum()))
    return np.quantile(draws,[.025,.975]).tolist()


def run(data_dir=Path('data'), out=Path('build'), download=False):
    data_dir=Path(data_dir); out=Path(out); data_dir.mkdir(exist_ok=True,parents=True); out.mkdir(exist_ok=True,parents=True)
    paths={name:data_dir/f'{name}.csv' for name in SOURCES}
    if download:
        for name,url in SOURCES.items():
            if not paths[name].exists(): urlretrieve(url,paths[name])
    rows, audit=cohort(paths); train,val,test=split(rows)
    Xt,yt=matrix(train); Xv,yv=matrix(val); Xe,ye=matrix(test)
    trial={str(l):fit(Xt,yt,l) for l in (.0001,.001,.01,.1)}
    val_losses={l:brier(yv,sigmoid(Xv@w)) for l,w in trial.items()}
    best=min(val_losses,key=val_losses.get)
    v_simple=baseline(train,val)
    deployed=val_losses[best]<brier(yv,v_simple)
    b=trial[best]; p=sigmoid(Xe@b); q=baseline(train,test)
    compare={'constant':metrics(ye, np.full(len(ye),np.mean(yt))),'species_age':metrics(ye,q),'logistic':metrics(ye,p)}
    groups={}
    for group,j,value in [('cats',2,True),('dogs',2,False),('under_6_months',3,0),('senior_7plus',3,3),('medical_support',4,1)]:
        sel=np.array([r[j]==value for r in test]); groups[group]=metrics(ye[sel],p[sel])
    cal=[]
    for low,high in [(0,.1),(.1,.2),(.2,.3),(.3,.4),(.4,.5),(.5,1.00001)]:
        sel=(p>=low)&(p<high); cal.append(dict(lo=low,hi=min(1.,high),n=int(sel.sum()), observed=float(ye[sel].mean()) if sel.any() else None, predicted=float(p[sel].mean()) if sel.any() else None))
    report=dict(train=len(train), validation=len(val), test=len(test),audit=audit, test_exit_types=dict(collections.Counter(r[-1] for r in test)), validation_brier=val_losses, validation_baseline_brier=brier(yv,v_simple), selected_penalty=best, deployed='logistic' if deployed else 'species_age', test_metrics=compare, logistic_minus_species_age_brier_interval=interval_delta(test,ye,p,q), groups=groups,calibration=cal, sha256={k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in paths.items()})
    rates=[[float(x) for x in baseline(train,[(None,None,bool(s),a) for a in range(5)])] for s in range(2)]
    model=dict(version='2026-12 prototype', weights=b.round(10).tolist(), feature_names=FEATURES, mode=report['deployed'], baseline_rates=rates, metrics=report)
    (out/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    (out/'model.js').write_text('globalThis.CareMatchModel = '+json.dumps(model,separators=(',',':'),allow_nan=False)+';\n')
    return report

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--data',type=Path,default=Path('data')); ap.add_argument('--out',type=Path,default=Path('build')); ap.add_argument('--download',action='store_true'); args=ap.parse_args()
    print(json.dumps(run(args.data,args.out,args.download),indent=2))
