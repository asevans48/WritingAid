exec(open(__import__("os").path.join(__import__("os").path.dirname(__file__), "measure.py")).read().split("random.seed(7)")[0])
import random
random.seed(11)
L = 400
def auc(a, b):
    a = np.asarray(a); b = np.asarray(b); return float(((b[:, None] > a[None, :]).mean()))
def ref_stats(vs):
    M = np.asarray(vs); mu = M.mean(0); sd = M.std(0, ddof=1); return mu, sd
def zd(x, mu, sd, floor):
    sd = np.maximum(sd, floor); keep = sd > 1e-9
    return float(np.sqrt((((np.asarray(x)-mu)[keep]/sd[keep])**2).mean()))
# a floor for sd from the pooled spread of all writers (so few chunks are not over-trusted)
pool = []
for name, t in texts.items():
    pool += vecs(chunks(t[:int(len(t)*0.6)], L))[:40]
POOL_SD = np.asarray(pool).std(0, ddof=1)
for N in (1000, 2000, 3000, 4000, 6000, 8000, 12000, 16000):
    same, other = [], []
    for name, t in texts.items():
        if len(t.split()) < 30000: continue
        cut = int(len(t)*0.6)
        allc = chunks(t[:cut], L)
        hc = chunks(t[cut:], L)
        for trial in range(4):
            start = random.randrange(0, max(1, len(allc) - N // L))
            ref = vecs(allc[start:start + max(2, N // L)])
            if len(ref) < 2: continue
            mu, sd = ref_stats(ref)
            for c in random.sample(hc, 5):
                v = vf.vector_of(c)
                if v is not None: same.append(zd(v, mu, sd, 0.5 * POOL_SD))
            for on, ot in random.sample(list(texts.items()), 4):
                if on == name: continue
                c = random.choice(chunks(ot[int(len(ot)*0.6):], L)); v = vf.vector_of(c)
                if v is not None: other.append(zd(v, mu, sd, 0.5 * POOL_SD))
    same = np.asarray(same)
    print(N, "AUC", round(auc(same, other), 3), "same p75", round(float(np.percentile(same, 75)), 3),
          "p90", round(float(np.percentile(same, 90)), 3), "other p50", round(float(np.percentile(other, 50)), 3),
          "same<1.4", round(float((same < 1.4).mean()), 3), "other>=1.4", round(float((np.asarray(other) >= 1.4).mean()), 3))
print("POOL_SD", [round(x, 3) for x in POOL_SD])
