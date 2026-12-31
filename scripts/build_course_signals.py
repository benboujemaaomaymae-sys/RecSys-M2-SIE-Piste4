"""Agrège les voisins OULAD par module pour les correspondances pédagogiques EduRec."""
import json, os
from collections import Counter, defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DATA=Path(os.environ.get("EDUREC_DATA_DIR", ROOT/"data"/"processed"))
catalog=json.loads((DATA/"ondevice_catalog.json").read_text(encoding="utf-8"))["items"]
neighbors=json.loads((DATA/"item_neighbors.json").read_text(encoding="utf-8"))["neighbors"]
by_id={x["id"]:x for x in catalog}
counts=Counter(x["module"] for x in catalog)
pop=Counter()
types=defaultdict(Counter)
edges=defaultdict(Counter)
for x in catalog:
 m=x["module"]; pop[m]+=float(x["popularity"]); types[m][x["category"]]+=1
 for edge in neighbors.get(x["id"],[]):
  other=by_id.get(edge["id"])
  if other and other["module"]!=m:
   edges[m][other["module"]]+=float(edge["similarity"])/counts[m]
peak=max(pop.values(),default=1)
matrix={}
for m in counts:
 high=max(edges[m].values(),default=0)
 matrix[m]={n:round(v/high,6) for n,v in edges[m].items()} if high else {}
result={"source":"OULAD item-neighbors agrégés par module, correspondances de cours pédagogiques",
 "popularity":{m:round(v/peak,6) for m,v in pop.items()},
 "module_similarity":matrix,
 "types":{m:{t:round(n/counts[m],6) for t,n in v.items()} for m,v in types.items()}}
out=ROOT/"data"/"processed"/"course_signals.json";out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
print("Modules :",len(counts),"liens intermodules :",sum(map(len,matrix.values())))
