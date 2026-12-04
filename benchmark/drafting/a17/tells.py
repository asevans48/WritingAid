exec(open(__import__("os").path.join(__import__("os").path.dirname(__file__), "measure.py")).read().split("random.seed(7)")[0])
from src.ai import ai_tells as at
import collections
per = collections.defaultdict(list); flags = 0; nchunks = 0; flag_kinds = collections.Counter()
flags_b = 0; nb = 0
for name, t in texts.items():
    cs = chunks(t, 2000)
    base = "\n\n".join(chunks(t, 2000)[:8])
    for c in cs[10:40]:
        r = at.rates(c)
        for k, v in r.items(): per[k].append(v)
        f = at.find(c); flags += len(f); nchunks += 1
        for x in f: flag_kinds[x.kind] += 1
        fb = at.find(c, baseline=base); flags_b += len(fb); nb += 1
for k, v in per.items():
    v = np.asarray(v); print(k, "p50", round(float(np.percentile(v,50)),2), "p95", round(float(np.percentile(v,95)),2), "p99", round(float(np.percentile(v,99)),2))
print("chunks", nchunks, "flags per 2000 words (no baseline)", round(flags/nchunks, 3), dict(flag_kinds))
print("flags per 2000 words (with the writer's own baseline)", round(flags_b/nb, 3))
