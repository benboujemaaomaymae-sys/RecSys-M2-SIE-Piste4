"""Compare la distribution des types OULAD train/test, à titre de référence offline."""
import json, os
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("EDUREC_DATA_DIR", ROOT / "data" / "processed"))
pairs = pd.read_csv(DATA / "interactions.csv", usecols=["id_site", "last_day"])
items = pd.read_csv(DATA / "items.csv", usecols=["id_site","code_module","code_presentation","activity_type"])
df = pairs.merge(items, on="id_site")
cut = df.groupby(["code_module","code_presentation"]).last_day.transform(lambda x: x.quantile(.8))
types = sorted(df.activity_type.fillna("unknown").unique())
df["activity_type"] = df.activity_type.fillna("unknown")
def distribution(rows):
    return rows.activity_type.value_counts().reindex(types, fill_value=0).to_numpy(dtype=float)
a, b = distribution(df[df.last_day <= cut]), distribution(df[df.last_day > cut])
a /= max(1,a.sum())
b /= max(1,b.sum())
m = (a+b)/2
def kl(x,y):
    mask = x > 0
    return float(np.sum(x[mask]*np.log2(x[mask]/y[mask])))
js = (kl(a,m)+kl(b,m))/2
result = {"scope":"OULAD train versus holdout, distribution des types, paires",
          "js_divergence_bits":round(js,6), "threshold_demo":0.1,
          "alert":bool(js > .1), "types":{t:{"train":round(float(x),5),"test":round(float(y),5)} for t,x,y in zip(types,a,b)},
          "limitation":"Comparaison offline de distribution. Aucune mesure de dérive terrain ou de concept sans labels récents."}
out = ROOT / "reports" / "generated" / "drift_reference.json"
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
print("Divergence JS (bits) :",result["js_divergence_bits"])
