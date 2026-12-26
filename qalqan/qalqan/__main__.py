"""python -m qalqan scan ПУТЬ…   |   python -m qalqan serve"""

from __future__ import annotations

import argparse
import json
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")  # файлы проверяются параллельными процессами

from . import __version__  # noqa: E402
from .classes import CLASSES  # noqa: E402

COLOR = {"high": "\033[31m", "medium": "\033[33m", "low": "\033[36m"}


def sarif(found: list) -> dict:
    """SARIF 2.1.0 — формат, который понимают GitHub Code Scanning и редакторы."""
    lv = {"high": "error", "medium": "warning", "low": "note"}
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "Qalqan", "version": __version__, "rules": [
                {"id": k, "shortDescription": {"text": v["en"]}, "help": {"text": v["fix_en"]}} for k, v in CLASSES.items()]}},
            "results": [{
                "ruleId": f.kind, "level": lv[f.severity], "message": {"text": f"{f.title}. {f.advice}"},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": f.file.replace("\\", "/")}, "region": {"startLine": f.line}}}],
            } for f in found],
        }],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="qalqan", description="ИИ-поиск уязвимостей в исходном коде")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan", help="проверить файлы и папки")
    s.add_argument("paths", nargs="+")
    s.add_argument("--level", choices=["low", "normal", "high"], default="normal", help="чувствительность: выше — больше находок и ложных тревог")
    s.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    s.add_argument("--lang", choices=["ru", "en"], default="ru")
    s.add_argument("--fail-on", choices=["high", "medium", "low"], help="код выхода 1, если есть находки этого уровня или выше (для CI)")
    v = sub.add_parser("serve", help="HTTP API")
    v.add_argument("--host", default="127.0.0.1")
    v.add_argument("--port", type=int, default=8017)
    a = ap.parse_args(argv)
    if a.cmd == "serve":
        from .server import serve

        serve(a.host, a.port)
        return 0
    from .scan import scan

    missing = [p for p in a.paths if not os.path.exists(p)]
    if missing:
        print("нет такого пути:", ", ".join(missing), file=sys.stderr)
        return 2
    found = scan(a.paths, a.level, a.lang)
    if a.format == "json":
        print(json.dumps([f.dict() for f in found], ensure_ascii=False, indent=1))
    elif a.format == "sarif":
        print(json.dumps(sarif(found), ensure_ascii=False, indent=1))
    else:
        tty = sys.stdout.isatty()
        for f in found:
            c, z = (COLOR[f.severity], "\033[0m") if tty else ("", "")
            print(f"{c}[{f.severity}]{z} {f.file}:{f.line}  {f.title}  ({f.function})\n    {f.code}\n    → {f.advice}\n")
        n = {k: sum(f.severity == k for f in found) for k in COLOR}
        print(f"Находок: {len(found)} (high {n['high']}, medium {n['medium']}, low {n['low']}). Это подсказки модели — проверьте каждую вручную.")
    rank = ["low", "medium", "high"]
    return int(bool(a.fail_on) and any(rank.index(f.severity) >= rank.index(a.fail_on) for f in found))


if __name__ == "__main__":
    raise SystemExit(main())
