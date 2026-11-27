import collections
import re
from pathlib import Path
from search.feed import parse_feed
from search.agent.verify import _platform
ps = parse_feed(Path("tests/fixtures/feed_sample.xml"))
c=collections.Counter(); ex=collections.defaultdict(list)
for p in ps:
    for v in p.variants:
        d=v.to_dict()
        blob = d["name"]+" "+d["description"]+" ".join(x["value"] for x in d["params"])
        if not re.search("astra|астра", blob, re.I): continue
        m=re.search(r"Платформа:([^•]*)", d["description"])
        listed = bool(m and re.search("astra|астра", m[1], re.I))
        item={"product_key":p.product_key,"title":d["name"],"sku":d["sku"],"params":d["params"],"description":d["description"]}
        r=_platform("Astra Linux",item)
        c[(listed,r)]+=1
        if r!="match" and len(ex[(listed,r)])<14 and "Крипто" not in d["name"]: ex[(listed,r)].append((d["name"][:200],(m[1] if m else "")[:100]))
print(c)
for k,v in ex.items():
    print(k)
    for x in v: print("  ",x)
