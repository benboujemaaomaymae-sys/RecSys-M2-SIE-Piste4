"""Évaluation chronologique commune OULAD. Dates approximées par début de présentation B/J."""
import json, os
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import sparse
from collections import Counter
import re

def tfidf_matrix(texts):
    tokens=[re.findall(r"\b\w+\b",t.lower()) for t in texts]
    vocab={t:i for i,t in enumerate(sorted({t for row in tokens for t in row}))}
    rows=[];cols=[];values=[]
    for r,row in enumerate(tokens):
        for t,n in Counter(row).items(): rows.append(r);cols.append(vocab[t]);values.append(n)
    m=sparse.csr_matrix((values,(rows,cols)),shape=(len(tokens),len(vocab)),dtype=float)
    df=np.asarray((m>0).sum(axis=0)).ravel()
    m=m.multiply(np.log((1+len(tokens))/(1+df))+1).tocsr()
    norms=np.sqrt(np.asarray(m.power(2).sum(axis=1)).ravel());norms[norms==0]=1
    return m.multiply(1/norms[:,None]).tocsr()

ROOT=Path(__file__).resolve().parents[1]
DATA=Path(os.environ.get("EDUREC_DATA_DIR",ROOT/"data"/"processed"))
pairs=pd.read_csv(DATA/"interactions.csv",dtype={"id_site":str,"user_key":str})
items=pd.read_csv(DATA/"items.csv",dtype={"id_site":str}).drop_duplicates("id_site")
df=pairs.merge(items,on="id_site",how="inner")
pres=df.code_presentation.astype(str).str.extract(r"^(\d{4})([BJ])$")
if pres.isna().any().any(): raise ValueError("Présentation OULAD inconnue")
start=pd.to_datetime(pres[0]+np.where(pres[1]=="B","-02-01","-10-01"))
df["date"]=start+pd.to_timedelta(df.last_day,unit="D")
train=df[df.date<"2014-03-01"].copy()
valid=df[(df.date>="2014-03-01") & (df.date<"2014-04-01")].copy()
test=df[df.date>="2014-04-01"].copy()
sites=sorted(train.id_site.unique()); users=sorted(train.user_key.unique())
si={v:i for i,v in enumerate(sites)}; ui={v:i for i,v in enumerate(users)}
X=sparse.csr_matrix((np.log1p(train.clicks.to_numpy(dtype=float)),
 (train.user_key.map(ui),train.id_site.map(si))),shape=(len(users),len(sites)),dtype=np.float32)
X.sum_duplicates()
norm=np.sqrt(np.asarray(X.power(2).sum(axis=0)).ravel()); norm[norm==0]=1
XN=X.multiply(1/norm).tocsr()
pop=np.asarray((X>0).sum(axis=0)).ravel().astype(float)
meta=items.set_index("id_site").loc[sites]
texts=(meta.code_module.astype(str)+" "+meta.activity_type.fillna("unknown").astype(str)+" "+meta.code_presentation.astype(str)).tolist()
T=tfidf_matrix(texts)
def scale(x):
 x=np.asarray(x,dtype=float).ravel(); high=x.max(initial=0)
 return x/high if high>0 else x
def samples(frame,n,seed):
 groups={u:set(g.id_site.map(si).dropna().astype(int)) for u,g in frame.groupby("user_key") if u in ui}
 eligible=[u for u,t in groups.items() if t and X[ui[u]].nnz]
 rng=np.random.default_rng(seed)
 return [(u,groups[u]) for u in rng.choice(eligible,min(n,len(eligible)),replace=False)]
def scores(u):
 row=XN[ui[u]]; seen=row.indices
 query=np.asarray(XN[:,seen].sum(axis=1)).ravel()
 cf=scale(np.asarray(XN.T @ query).ravel())
 content=scale((T @ sparse.csr_matrix(T[seen].sum(axis=0)).T).toarray().ravel())
 return seen,scale(pop),cf,content
def rank(score,seen,k=10):
 s=score.copy();s[seen]=-np.inf
 return np.argsort(-s,kind="stable")[:min(k,len(s)-len(seen))]
def quality(r,truth,k=10):
 hits=np.array([int(i in truth) for i in r],dtype=float)
 dcg=np.sum(hits/np.log2(np.arange(len(hits))+2))
 ideal=np.sum(1/np.log2(np.arange(min(k,len(truth)))+2))
 return [hits.sum()/k,hits.sum()/len(truth),dcg/ideal if ideal else 0,
         float(hits.any()),1/(np.flatnonzero(hits)[0]+1) if hits.any() else 0]
val=samples(valid,100,41); held=samples(test,300,42)
if not val or not held: raise RuntimeError("Échantillon temporel insuffisant")
weights=[(.5,.35,.15),(.7,.2,.1),(.8,.1,.1)]
cached=[(*scores(u),truth) for u,truth in val]
def blend(p,c,t,w): return w[0]*p+w[1]*c+w[2]*t
def val_score(w):
 return np.mean([quality(rank(blend(p,c,t,w),seen),truth)[2] for seen,p,c,t,truth in cached])
chosen=max(weights,key=val_score)
names=["popularite","item_cf","tfidf","hybride","hybride_mmr"]
results={n:[] for n in names}; exposed={n:set() for n in names}
for u,truth in held:
 seen,p,c,t=scores(u); h=blend(p,c,t,chosen)
 shortlist=np.array(rank(h,seen,100),dtype=int); mmr=[]
 similarities=(T[shortlist] @ T[shortlist].T).toarray()
 redundancy=np.zeros(len(shortlist)); available=np.ones(len(shortlist),dtype=bool)
 for _ in range(min(10,len(shortlist))):
  values=.72*h[shortlist]-.28*redundancy
  values[~available]=-np.inf
  j=int(np.argmax(values));mmr.append(int(shortlist[j]));available[j]=False
  redundancy=np.maximum(redundancy,similarities[:,j])
 for name,r in zip(names,[rank(p,seen),rank(c,seen),rank(t,seen),rank(h,seen),mmr]):
  results[name].append(quality(r,truth));exposed[name].update(map(int,r))
summary={}
for name in names:
 vals=np.mean(results[name],axis=0)
 summary[name]={k:round(float(v),6) for k,v in zip(["precision","recall","ndcg","hit_rate","mrr"],vals)}
 summary[name]["coverage"]=round(len(exposed[name])/len(sites),6)
out={"protocol":"chronologie commune sur last_day et dates de début approximées B=1 février, J=1 octobre",
 "train_before":"2014-03-01","validation_before":"2014-04-01",
 "train_pairs":len(train),"validation_pairs":len(valid),"test_pairs":len(test),
 "validation_users":len(val),"test_users":len(held),"candidate_items":len(sites),
 "weights_pop_cf_content":chosen,"validation_ndcg":{str(w):round(float(val_score(w)),6) for w in weights},
 "mmr_lambda":.72,"metrics":summary,
 "limitations":["dates de début approximées au premier jour du mois","paires agrégées affectées selon last_day",
 "uniquement items présents dans train et utilisateurs avec historique train","pas de résultat terrain"]}
outpath=ROOT/"reports"/"generated"/"calendar_evaluation.json";outpath.parent.mkdir(parents=True,exist_ok=True)
outpath.write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(out,indent=2,ensure_ascii=False))
