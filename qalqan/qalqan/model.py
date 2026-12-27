"""Запуск обученной сети на чистом numpy (без torch). Веса — weights.npz и vocab.json рядом с этим файлом."""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from .classes import NAMES
from .lex import lex

LANGS = ["python", "js", "java", "go", "ruby"]
WINDOW, STEP, HASHED = 400, 300, 1024


def _norm(x: np.ndarray, w: np.ndarray, b: np.ndarray) -> np.ndarray:
    m = x.mean(-1, keepdims=True)
    return (x - m) / np.sqrt(((x - m) ** 2).mean(-1, keepdims=True) + 1e-5) * w + b


class Model:
    def __init__(self, folder: Path | None = None):
        folder = folder or Path(__file__).parent
        z = np.load(folder / "weights.npz")
        self.w = {k: z[k].astype(np.float32) for k in z.files}
        self.dil = [int(d) for d in z["dil"]]
        self.vocab: dict[str, int] = json.loads((folder / "vocab.json").read_text("utf-8"))
        order = np.argsort(-self.w["calib_q"])
        self.q = self.w["calib_q"][order]  # доли обычных функций: 0.3 … 0.001
        self.calib = self.w["calib"][order]  # пороги оценки для этих долей, по выходам

    def ids(self, tokens: list[str]) -> np.ndarray:
        n = len(self.vocab)
        return np.array([self.vocab.get(t) if t in self.vocab else n + int(hashlib.md5(t.encode()).hexdigest()[:8], 16) % HASHED for t in tokens] or [0])

    def forward(self, ids: np.ndarray, lang: int) -> np.ndarray:
        """Вклад каждого токена в каждый выход: (токены, 1 + 2 × классы). Сумма по токенам — оценка."""
        w = self.w
        h = (w["emb.weight"][ids] + w["lang.weight"][lang]) * 12
        n, d = h.shape
        for i, k in enumerate(self.dil):
            x = _norm(h, w[f"norm.{i}.weight"], w[f"norm.{i}.bias"])
            c = np.zeros_like(x) + w[f"conv.{i}.bias"]
            kern = w[f"conv.{i}.weight"][:, 0]  # (d, 5)
            for j in range(5):
                s = (j - 2) * k
                a, b = max(0, -s), min(n, n - s)
                if a < b:
                    c[a:b] += x[a + s : b + s] * kern[:, j]
            y = c @ w[f"mix.{i}.weight"].T + w[f"mix.{i}.bias"]
            y = np.maximum(y[:, :d], 0) / (1 + np.exp(-np.clip(y[:, d:], -30, 30)))
            h = h + y @ w[f"out.{i}.weight"].T + w[f"out.{i}.bias"]
        h = _norm(h, w["last.weight"], w["last.bias"])
        q = h @ w["query.weight"].T + w["query.bias"]
        q = np.exp(q - q.max(0))
        return q / q.sum(0) * (h @ w["value.weight"].T + w["value.bias"])

    def score(self, code: str, lang: str) -> tuple[np.ndarray, np.ndarray]:
        """Оценки всех выходов и вклад строк кода в них: (строки, выходы)."""
        toks = lex(code, lang)
        li = LANGS.index(lang)
        outs = len(self.w["query.bias"])
        lines = np.zeros((code.count("\n") + 1, outs), np.float32)
        best = np.full(outs, -99.0, np.float32)
        ids = self.ids([t for t, _ in toks])
        at = np.array([k for _, k in toks] or [0])
        for s in range(0, max(1, len(ids) - (WINDOW - STEP)), STEP):
            part = self.forward(ids[s : s + WINDOW], li)
            total = part.sum(0)
            up = total > best
            own = np.zeros_like(lines)
            np.add.at(own, np.minimum(at[s : s + WINDOW], len(lines) - 1), part)
            lines[:, up] = own[:, up]
            best[up] = total[up]
        return best, lines

    def pattern(self, total: np.ndarray, allowed: list[int]) -> tuple[int, float]:
        """Самый вероятный известный опасный приём: (номер класса, вероятность)."""
        n = len(NAMES)
        k = max(allowed, key=lambda i: total[1 + n + i])
        return k, float(1 / (1 + np.exp(-total[1 + n + k])))

    def similar(self, total: np.ndarray, allowed: list[int]) -> tuple[int, float]:
        """Сходство с кодом, где раньше находили CVE: (номер класса, доля обычных функций с такой же оценкой)."""
        r = [np.exp(np.interp(total[1 + k], self.calib[:, 1 + k], np.log(self.q))) for k in range(len(NAMES))]
        k = min(allowed, key=lambda i: (r[i], -total[1 + i]))
        return k, float(r[k])


@lru_cache(1)
def load() -> Model:
    return Model()
