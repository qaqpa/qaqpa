"""Проверка текста, файла или папки с кодом."""

from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Iterator

from .classes import CLASSES, NAMES, NEEDS
from .lex import lex
from .model import load
from .split import language, split

SKIP_DIRS = {"node_modules", "vendor", "dist", "build", "out", "target", "venv", "env", "__pycache__", "site-packages", "third_party", "coverage"}
MAX_BYTES = 600_000
# чувствительность → (наименьшая уверенность в приёме, предел редкости для «похоже на CVE»; 0 — не показывать)
LEVELS = {"low": (0.9, 0.0), "normal": (0.5, 0.0), "high": (0.2, 0.003)}


@dataclass
class Finding:
    file: str
    line: int  # самая подозрительная строка
    start: int  # границы функции
    end: int
    function: str
    kind: str  # ключ из classes.CLASSES
    title: str
    severity: str  # high / medium / low
    confidence: float  # 0…1, уверенность модели
    basis: str  # pattern — известный опасный приём, cve — похоже на код, где раньше находили CVE
    code: str
    advice: str

    def dict(self) -> dict:
        return asdict(self)


def scan_text(text: str, lang: str, file: str = "<text>", level: str = "normal", ui: str = "ru") -> list[Finding]:
    """lang: python, js (и TypeScript), java (и Kotlin), go, ruby."""
    model, limit = load(), LEVELS[level]
    lines = text.split("\n")
    out = []
    for c in split(text, lang):
        if len(lex(c.code, lang)) < 8:  # пустые строки и комментарии
            continue
        total, by_line = model.score(c.code, lang)
        allowed = [i for i, n in enumerate(NAMES) if n not in NEEDS or NEEDS[n].search(c.code)]
        k, p = model.pattern(total, allowed)
        hit, basis = 1 + len(NAMES) + k, "pattern"
        if p < limit[0]:
            k, rare = model.similar(total, allowed)
            if rare > limit[1]:
                continue
            hit, basis, p = 1 + k, "cve", 0.1
        own = by_line[:, hit]
        line = c.start + int(own.argmax())
        info = CLASSES[NAMES[k]]
        out.append(Finding(
            file, line, c.start, c.end, c.name, NAMES[k], info["en" if ui == "en" else "ru"],
            "low" if basis == "cve" or p < 0.5 else "high" if p >= 0.9 else "medium",
            round(p, 3), basis, lines[line - 1].strip()[:200], info["fix_en" if ui == "en" else "fix_ru"],
        ))
    return out


def files(root: str | Path) -> Iterator[Path]:
    root = Path(root)
    if root.is_file():
        yield root
        return
    for d, dirs, names in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not x.startswith("."))
        for n in sorted(names):
            p = Path(d) / n
            if language(n) and ".min." not in n and not n.endswith(".d.ts") and p.stat().st_size <= MAX_BYTES:
                yield p


def scan_file(path: str | Path, level: str = "normal", ui: str = "ru") -> list[Finding]:
    lang = language(str(path))
    if not lang:
        return []
    text = Path(path).read_text("utf-8", "replace").replace("\r\n", "\n")
    if len(text) / (text.count("\n") + 1) > 300:  # сжатый код
        return []
    return scan_text(text, lang, str(path), level, ui)


def _one(a: tuple) -> list[Finding]:
    return scan_file(*a)


def scan(paths: Iterable[str | Path], level: str = "normal", ui: str = "ru", workers: int | None = None) -> list[Finding]:
    todo = [(p, level, ui) for r in paths for p in files(r)]
    if len(todo) < 8 or workers == 1:
        res = map(_one, todo)
    else:
        with ProcessPoolExecutor(workers) as ex:
            res = list(ex.map(_one, todo, chunksize=4))
    out = [f for part in res for f in part]
    return sorted(out, key=lambda f: -f.confidence)
