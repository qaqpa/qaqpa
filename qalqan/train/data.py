"""Загрузка датасета и честное деление: один и тот же пакет (и копии его кода) не попадает и в обучение, и в проверку."""

from __future__ import annotations

import collections
import difflib
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qalqan.classes import NAMES, groups  # noqa: E402
from qalqan.lex import lex  # noqa: E402

LANGS = ["python", "js", "java", "go", "ruby"]
MAXLEN = 400
HASHED = 1024  # корзины для редких слов
SPECIAL = ["<pad>", "<mask>"]


def owner(r: dict) -> str:
    """Чей это код: у Go — организация на GitHub, у npm — область, у Maven — группа."""
    p = r["pkg"].lower()
    if r["eco"] == "Go":
        return "go:" + "/".join(p.split("/")[:2])
    if r["eco"] == "Maven":
        return "mvn:" + ".".join(p.split(":")[0].split(".")[:3])
    if p.startswith("@"):
        return "x:" + p.split("/")[0][1:]
    return "x:" + p.replace("_", "-").split("-")[0]


def bucket(key: str) -> str:
    h = int(hashlib.md5(key.encode()).hexdigest(), 16) % 100
    return "test" if h < 15 else "val" if h < 25 else "train"


def read(path: str) -> list[dict]:
    rows = []
    try:
        with gzip.open(path, "rt") as f:
            for line in f:
                rows.append(json.loads(line))
    except EOFError:
        pass
    return rows


def tokens(code: str, lang: str) -> list[str]:
    return [t for t, _ in lex(code, lang)][:MAXLEN]


def changed(old: str, new: str, lang: str) -> list[bool]:
    """Для каждого токена старой версии: стоит ли он на строке, которую изменило исправление (или рядом со вставкой)."""
    a, b = [x.strip() for x in old.split("\n")], [x.strip() for x in new.split("\n")]
    hot = set()
    for op, i1, i2, _, _ in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "insert":
            hot |= {i1 - 1, i1}
        elif op != "equal":
            hot |= set(range(i1, i2))
    return [k in hot for _, k in lex(old, lang)][:MAXLEN]


def build_vocab(seqs: list[list[str]], size: int) -> dict[str, int]:
    c = collections.Counter(t for s in seqs for t in s)
    words = [w for w, n in c.most_common(size) if n >= 4]
    return {w: i for i, w in enumerate(SPECIAL + words)}


def encode(seq: list[str], vocab: dict[str, int]) -> np.ndarray:
    n = len(vocab)
    return np.array([vocab[t] if t in vocab else n + int(hashlib.md5(t.encode()).hexdigest()[:8], 16) % HASHED for t in seq] or [0], np.int32)


def label(cwes: list[str]) -> np.ndarray:
    y = np.zeros(len(NAMES), np.float32)
    y[groups(cwes)] = 1
    return y
