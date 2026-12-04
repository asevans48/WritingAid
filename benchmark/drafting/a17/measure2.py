exec(open(__import__("os").path.join(__import__("os").path.dirname(__file__), "measure.py")).read().split("random.seed(7)")[0])
import random
random.seed(7)
def auc(a, b):  # P(other > same)
    a = np.asarray(a); b = np.asarray(b)
    return float(((b[:, None] > a[None, :]).mean()))
def zd(x, mu, sd, keep):
    return float(np.sqrt((((np.asarray(x)-mu)[keep]/sd[keep])**2).mean()))
out = {}
for L in (200, 300, 400, 600, 1000):
    same, other, own_ref = [], [], []
    for name, t in texts.items():
        if len(t.split()) < 30000: continue
        cut = int(len(t)*0.6)
        ref_v = vecs(chunks(t[:cut], L))
        if len(ref_v) < 15: continue
        M = np.asarray(ref_v); mu = M.mean(0); sd = M.std(0, ddof=1); keep = sd > 1e-9
        hc = chunks(t[cut:], L); random.shuffle(hc)
        for c in hc[:15]:
            v = vf.vector_of(c)
            if v is not None: same.append(zd(v, mu, sd, keep))
        for on, ot in texts.items():
            if on == name: continue
            oc = chunks(ot[int(len(ot)*0.6):], L); random.shuffle(oc)
            for c in oc[:2]:
                v = vf.vector_of(c)
                if v is not None: other.append(zd(v, mu, sd, keep))
    q = lambda a, p: round(float(np.percentile(a, p)), 3)
    print(L, "AUC", round(auc(same, other), 3), "same p50/p75/p90", q(same,50), q(same,75), q(same,90),
          "other p10/p25/p50", q(other,10), q(other,25), q(other,50), "n", len(same), len(other))
