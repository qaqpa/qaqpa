"""Проверка на чужих наборах: примеры из тестов анализаторов gosec (Go) и bandit (Python). В обучении их нет.

    python tests/external.py gosec.zip bandit.tgz [level]

gosec.zip — https://proxy.golang.org/github.com/securego/gosec/v2/@v/<версия>.zip, bandit.tgz — исходники bandit с PyPI.
Архивы читаются в памяти, код из них не запускается. Для разметки bandit нужен сам пакет bandit (pip install bandit).
"""

from __future__ import annotations

import collections
import io
import json
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qalqan.scan import scan_text  # noqa: E402
from qalqan.split import split  # noqa: E402

GOSEC = {
    "sqli": ["g201", "g202", "g701"], "injection": ["g204", "g702"], "xss": ["g203", "g705"], "path": ["g304", "g305", "g703"],
    "ssrf": ["g107", "g704", "g710"], "crypto": ["g101", "g401", "g402", "g404", "g405"],
}
BANDIT = {
    "B608": "sqli", "B102": "injection", "B307": "injection", "B602": "injection", "B605": "injection", "B604": "injection", "B301": "parsing", "B302": "parsing",
    "B506": "parsing", "B313": "parsing", "B314": "parsing", "B318": "parsing", "B320": "parsing", "B105": "crypto", "B106": "crypto", "B324": "crypto", "B303": "crypto",
    "B501": "crypto", "B311": "crypto", "B703": "xss", "B308": "xss", "B701": "xss", "B202": "path", "B201": "crypto",
}


def gosec(file: str, level: str) -> None:
    z = zipfile.ZipFile(file)
    print(f"gosec: {'класс':10} {'найдено':>12} {'верный класс':>14} {'безопасные молчат':>20}")
    sums = [0] * 5
    for cls, ids in GOSEC.items():
        n = [0] * 5
        for name in z.namelist():
            if not any(f"/{i}_samples.go" in name for i in ids):
                continue
            text = z.read(name).decode()
            for m in re.finditer(r"\{\[\]string\{(.*?)\},\s*(\d+),\s*(?:gosec\.|config|func)", text, re.S):
                code = "\n".join(re.findall(r"`(.*?)`", m.group(1), re.S))
                found = scan_text(code, "go", level=level)
                if int(m.group(2)):
                    n[0] += 1
                    n[1] += bool(found)
                    n[2] += any(f.kind == cls for f in found)
                else:
                    n[3] += 1
                    n[4] += not found
        sums = [a + b for a, b in zip(sums, n)]
        print(f"       {cls:10} {n[1]:>6}/{n[0]:<5} {n[2]:>8}/{n[0]:<5} {n[4]:>12}/{n[3]}")
    print(f"       {'всего':10} {sums[1]:>6}/{sums[0]:<5} {sums[2]:>8}/{sums[0]:<5} {sums[4]:>12}/{sums[3]}")


def bandit(file: str, level: str) -> None:
    src = {}
    with tarfile.open(fileobj=io.BytesIO(Path(file).read_bytes())) as t:
        for m in t:
            if m.isfile() and "/examples/" in m.name and m.name.endswith(".py"):
                src[m.name.rsplit("/", 1)[-1]] = t.extractfile(m).read().decode("utf-8", "replace")
    marks = collections.defaultdict(list)
    with tempfile.TemporaryDirectory() as d:
        for n, s in src.items():
            Path(d, n).write_text(s, "utf-8")
        # bandit только разбирает файлы, не выполняя их
        out = subprocess.run([sys.executable, "-m", "bandit", "-r", d, "-f", "json", "-q"], capture_output=True, text=True).stdout
        for r in json.loads(out[out.index("{") :])["results"]:
            marks[Path(r["filename"]).name].append((r["line_number"], r["test_id"]))
    n = collections.defaultdict(lambda: [0, 0, 0])
    quiet = total = 0
    for name, s in src.items():
        found = scan_text(s, "python", level=level)
        for c in split(s, "python"):
            ids = {BANDIT.get(t) for ln, t in marks[name] if c.start <= ln <= c.end}
            here = [f for f in found if f.start == c.start]
            for k in ids - {None}:
                n[k][0] += 1
                n[k][1] += bool(here)
                n[k][2] += any(f.kind == k for f in here)
            if not any(c.start <= ln <= c.end for ln, _ in marks[name]):
                total += 1
                quiet += not here
    print(f"bandit: {'класс':10} {'найдено':>11} {'верный класс':>14}")
    for k, v in n.items():
        print(f"        {k:10} {v[1]:>6}/{v[0]:<4} {v[2]:>8}/{v[0]}")
    a, b, c = (sum(v[i] for v in n.values()) for i in range(3))
    print(f"        {'всего':10} {b:>6}/{a:<4} {c:>8}/{a};  участки без замечаний bandit, где модель молчит: {quiet}/{total}")


if __name__ == "__main__":
    lv = sys.argv[3] if len(sys.argv) > 3 else "normal"
    gosec(sys.argv[1], lv)
    bandit(sys.argv[2], lv)
