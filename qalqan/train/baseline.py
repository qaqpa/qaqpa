"""Точка отсчёта: логистическая регрессия на n-граммах токенов. python train/baseline.py data.jsonl.gz"""

import sys

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.linear_model import SGDClassifier
from sklearn.metrics import average_precision_score, roc_auc_score

import data as D

rows = D.read(sys.argv[1])
seen, X = {}, {"train": [], "test": []}
rows.sort(key=lambda r: D.bucket(D.owner(r)) != "train")
for r in rows:
    s = D.bucket(D.owner(r))
    if s == "val":
        continue
    key = " ".join(D.tokens(r["old"], r["lang"]))
    if key in seen:
        continue
    seen[key] = 1
    X[s].append((key, " ".join(D.tokens(r["new"], r["lang"])) if r["kind"] == "pair" else None, r["kind"] == "pair", D.label(r["cwes"])))
hv = HashingVectorizer(ngram_range=(1, 3), n_features=2**21, analyzer=lambda t: (lambda w: w + [a + " " + b for a, b in zip(w, w[1:])] + [a + " " + b + " " + c for a, b, c in zip(w, w[1:], w[2:])])(t.split(" ")), alternate_sign=False)
tr, te = X["train"], X["test"]
A = hv.transform([t[0] for t in tr] + [t[1] for t in tr if t[2]])
y = np.r_[[int(t[2]) for t in tr], np.zeros(sum(t[2] for t in tr))]
m = SGDClassifier(loss="log_loss", alpha=3e-7, max_iter=12, tol=None, random_state=0).fit(A, y)
bad, oth = [t for t in te if t[2]], [t for t in te if not t[2]]
sa, sb, so = (m.decision_function(hv.transform(v)) for v in ([t[0] for t in bad], [t[1] for t in bad], [t[0] for t in oth]))
Y, S = np.r_[np.ones(len(sa)), np.zeros(len(so))], np.r_[sa, so]
la, lo = np.array([t[0].count(" ") for t in bad]), np.array([t[0].count(" ") for t in oth])
near = np.argsort(np.abs(lo[None] - la[:, None]), 1)[:, :3]
print(f"AUC {roc_auc_score(Y, S):.3f}  AP {average_precision_score(Y, S):.3f}  доля уязвимых {Y.mean():.3f}  при той же длине {(sa[:, None] > so[near]).mean():.3f}  выше исправленной {(sa > sb).mean():.3f}")
B = hv.transform([t[0] for t in tr if t[2]])
C = hv.transform([t[0] for t in bad])
yt = np.stack([t[3] for t in bad])
P = np.stack([SGDClassifier(loss="log_loss", alpha=1e-6, max_iter=8, tol=None, random_state=0).fit(B, [t[3][k] for t in tr if t[2]]).decision_function(C) for k in range(yt.shape[1])], 1)
has = yt.any(1)
print(f"класс: top-1 {yt[np.arange(len(yt)), P.argmax(1)][has].mean():.3f}  чаще всего встречающийся {yt[has].mean(0).max():.3f}")
