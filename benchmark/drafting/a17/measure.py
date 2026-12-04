"""A.17 measurement: no model. How a single passage of L words compares
with a writer's chunks, for the same writer (held out) and for others."""
import sys, re, random, math, json
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3]))
from pathlib import Path
import numpy as np
from src.ai import voice_fingerprint as vf, voice_groups as vg

CORPUS = Path.home() / ".creativeos/corpus_downloads"
FICTION = ["gutenberg-dracula.txt", "gutenberg-emma.txt", "gutenberg-frankenstein.txt",
           "gutenberg-great-gatsby.txt", "gutenberg-call-of-wild.txt", "gutenberg-carmilla.txt",
           "gutenberg-anne-green-gables.txt", "gutenberg-age-of-innocence.txt",
           "gutenberg-dubliners.txt", "gutenberg-far-from-madding-crowd.txt",
           "gutenberg-deerslayer.txt", "gutenberg-20000-leagues.txt"]

def body(t):
    s = t.find("*** START"); e = t.find("*** END")
    t = t[t.find("\n", s)+1:e] if s >= 0 and e > s else t
    return t

def paras(t):
    return [p.strip() for p in re.split(r"\n\s*\n", t) if len(p.split()) > 3]

def chunks(t, L):
    out, cur, n = [], [], 0
    for p in paras(t):
        cur.append(p); n += len(p.split())
        if n >= L:
            out.append("\n\n".join(cur)); cur, n = [], 0
    return out

def zdist(x, M):
    M = np.asarray(M); mu = M.mean(0); sd = M.std(0, ddof=1)
    tot = sd.copy(); keep = tot > 1e-9
    return float(np.sqrt((((np.asarray(x)-mu)[keep]/sd[keep])**2).mean()))

def vecs(cs):
    return [v for v in (vf.vector_of(c) for c in cs) if v is not None]

texts = {}
for f in FICTION:
    p = CORPUS / f
    if p.exists():
        texts[f.split("-",1)[1][:-4]] = body(p.read_text(encoding="utf-8", errors="ignore"))
kid = "\n\n".join((Path(__file__).resolve().parents[1]/f"writer_ch{n}.txt").read_text() for n in range(1, 8))
texts["kidnapped"] = kid
print({k: len(v.split()) for k, v in texts.items()})
random.seed(7)
res = {}
for L in (150, 250, 400, 600, 1000):
    same_z, other_z, same_s, other_s = [], [], [], []
    for name, t in texts.items():
        words = t.split()
        if len(words) < 30000: continue
        # writer's reference: first 60%; held-out passages from the last 40%
        cut = int(len(t) * 0.6)
        ref, held = t[:cut], t[cut:]
        ref_v = vecs(chunks(ref, 250))
        if len(ref_v) < 20: continue
        hc = chunks(held, L)
        random.shuffle(hc)
        for c in hc[:15]:
            v = vf.vector_of(c)
            if v is None: continue
            same_z.append(zdist(v, ref_v))
            sub = vecs(chunks(c, 125)) or [v]
            same_s.append(vg.separation(sub, ref_v))
        for oname, ot in texts.items():
            if oname == name: continue
            oc = chunks(ot[int(len(ot)*0.6):], L); random.shuffle(oc)
            for c in oc[:2]:
                v = vf.vector_of(c)
                if v is None: continue
                other_z.append(zdist(v, ref_v))
                sub = vecs(chunks(c, 125)) or [v]
                other_s.append(vg.separation(sub, ref_v))
    q = lambda a, p: float(np.percentile(a, p))
    res[L] = dict(n_same=len(same_z), n_other=len(other_z),
                  z_same_p50=q(same_z,50), z_same_p90=q(same_z,90), z_same_p95=q(same_z,95),
                  z_other_p10=q(other_z,10), z_other_p50=q(other_z,50),
                  s_same_p90=q(same_s,90), s_other_p10=q(other_s,10), s_other_p50=q(other_s,50))
    print(L, json.dumps({k: round(v, 3) if isinstance(v, float) else v for k, v in res[L].items()}))
