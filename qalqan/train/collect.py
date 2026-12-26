"""Собирает датасет из настоящих уязвимостей: OSV → последняя уязвимая и исправленная версии пакета → изменённые функции.

    python train/collect.py КАТАЛОГ_OSV ВЫХОД.jsonl.gz [потоки]

КАТАЛОГ_OSV — файлы {PyPI,npm,Go,RubyGems,Maven}.zip с https://osv-vulnerabilities.storage.googleapis.com/<экосистема>/all.zip
Архивы пакетов читаются только в памяти: на диск не распаковываются и не выполняются.
"""

from __future__ import annotations

import gzip
import io
import json
import multiprocessing as mp
import random
import re
import sys
import tarfile
import time
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qalqan.lex import fingerprint  # noqa: E402
from qalqan.split import language, split  # noqa: E402

LIMIT = 12_000_000  # байт на архив
MAX_CHANGED = 14  # больше изменённых функций — непонятно, какая из них исправляла уязвимость
SKIP = re.compile(
    r"(^|/)(tests?|testing|__tests__|spec|specs|docs?|examples?|samples?|demo|fixtures?|bench(marks?)?|node_modules|vendor|third_party|"
    r"locales?|migrations|testdata|e2e|mocks?|generated|bundles?|umd|\.github)/|\.min\.|\.bundle\.|\.d\.ts$|\.pb\.go$|_pb2(_grpc)?\.py$|_test\.go$|"
    r"(^|/)(test_[^/]*|conftest|setup)\.py$|\.(test|spec|stories|umd|prod|production)\.|_(spec|test)\.rb$|(Test|Tests|IT)\.(java|kt)$",
    re.I,
)


def fetch(url: str, headers: dict | None = None, limit: int = LIMIT) -> bytes | None:
    for k in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "python-urllib", **(headers or {})})
            with urllib.request.urlopen(req, timeout=25) as r:
                if int(r.headers.get("Content-Length") or 0) > limit:
                    return None
                data = r.read(limit + 1)
                return None if len(data) > limit else data
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503):
                return None
        except Exception:
            pass
        time.sleep(1.5 * (k + 1))
    return None


def vkey(v: str) -> tuple:
    """Порядок версий; предварительные (alpha, rc…) меньше окончательных."""
    v = v.lstrip("v").split("+")[0]
    m = re.match(r"\d+(?:\.\d+)*", v)
    nums = [int(x) for x in m.group().split(".")] if m else [0]
    while len(nums) > 1 and nums[-1] == 0:
        nums.pop()
    rest = v[m.end() :] if m else v
    final = not rest or bool(re.match(r"[.-]?(final|release|ga|jre|android|post|\d)", rest, re.I))
    return (tuple(nums), 1 if final else 0, rest)


def previous(versions: list[str], introduced: str, fixed: str) -> str | None:
    hi, lo = vkey(fixed), vkey(introduced or "0")
    ok = [v for v in versions if lo <= vkey(v) < hi and vkey(v)[1]] or [v for v in versions if lo <= vkey(v) < hi]
    return max(ok, key=vkey) if ok else None


def sources(eco: str, pkg: str, ver: str, meta: dict | None) -> dict[str, str]:
    """Исходники пакета: путь → текст."""
    q = urllib.parse.quote
    data = None
    if eco == "PyPI":
        info = json.loads(fetch(f"https://pypi.org/pypi/{q(pkg)}/{q(ver)}/json", limit=30_000_000) or b"{}")
        files = info.get("urls", [])
        pick = [f for f in files if f["packagetype"] == "sdist"] or [f for f in files if f["filename"].endswith("any.whl")]
        if pick and pick[0]["size"] <= LIMIT:
            data = fetch(pick[0]["url"])
    elif eco == "npm":
        url = (meta or {}).get("tar", {}).get(ver)
        data = fetch(url) if url else None
    elif eco == "Go":
        esc = re.sub(r"[A-Z]", lambda m: "!" + m.group().lower(), pkg)
        data = fetch(f"https://proxy.golang.org/{esc}/@v/{ver}.zip")
    elif eco == "RubyGems":
        data = fetch(f"https://rubygems.org/gems/{q(pkg)}-{q(ver)}.gem")
    elif eco == "Maven":
        g, a = pkg.split(":")
        data = fetch(f"https://repo1.maven.org/maven2/{g.replace('.', '/')}/{a}/{q(ver)}/{a}-{q(ver)}-sources.jar")
    if not data:
        return {}
    out: dict[str, str] = {}

    def add(path: str, size: int, read) -> None:
        p = path.replace("\\", "/")
        if eco == "Go":
            p = p.split("@", 1)[-1]
        if eco in ("PyPI", "npm", "Go") and not (eco == "PyPI" and path.endswith("whl")):
            p = p.split("/", 1)[-1] if "/" in p else p
        if not language(p) or SKIP.search(p) or size > 400_000 or len(out) > 6000:
            return
        t = read().decode("utf-8", "replace")
        if len(t) > 200 and len(t) / (t.count("\n") + 1) > 160:  # минифицировано
            return
        out[p] = t.replace("\r\n", "\n")

    def tar(b: bytes, mode: str) -> None:
        with tarfile.open(fileobj=io.BytesIO(b), mode=mode) as t:
            for m in t:
                if m.isfile():
                    add(m.name, m.size, lambda m=m: t.extractfile(m).read())

    if data[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for i in z.infolist():
                add(i.filename, i.file_size, lambda i=i: z.read(i))
    elif eco == "RubyGems":
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            tar(t.extractfile("data.tar.gz").read(), "r:gz")
    else:
        tar(data, "r:*")
    return out


def functions(text: str, lang: str) -> dict[tuple[str, int], str]:
    seen: dict[str, int] = {}
    out = {}
    for c in split(text, lang, leftovers=False):
        k = seen.get(c.name, 0)
        seen[c.name] = k + 1
        out[(c.name, k)] = c.code
    return out


def work(job: dict) -> list[dict]:
    eco, pkg, fixed = job["eco"], job["pkg"], job["fixed"]
    try:
        meta = None
        versions = job["versions"]
        if eco == "npm":
            raw = fetch(f"https://registry.npmjs.org/{pkg.replace('/', '%2F')}", {"Accept": "application/vnd.npm.install-v1+json"}, 40_000_000)
            vs = json.loads(raw or b"{}").get("versions", {})
            meta = {"tar": {v: d["dist"]["tarball"] for v, d in vs.items()}}
            versions = list(vs)
        elif eco == "Go":
            esc = re.sub(r"[A-Z]", lambda m: "!" + m.group().lower(), pkg)
            versions = (fetch(f"https://proxy.golang.org/{esc}/@v/list") or b"").decode().split()
            fixed = next((v for v in versions if v.lstrip("v") == fixed.lstrip("v")), None)
            if not fixed:
                return []
        prev = previous(versions, job["introduced"], fixed)
        if not prev:
            return []
        old = sources(eco, pkg, prev, meta)
        new = sources(eco, pkg, fixed, meta) if old else {}
        if not new:
            return []
        changed, same, dup = [], [], set()
        for path, text in old.items():
            t2 = new.get(path)
            if t2 is None:
                continue
            lang = language(path)
            if text == t2:
                same.append((path, lang, text))
                continue
            f1, f2 = functions(text, lang), functions(t2, lang)
            for key, a in f1.items():
                b = f2.get(key)
                if b is None or a == b:
                    continue
                x, y = fingerprint(a, lang), fingerprint(b, lang)
                if x == y or re.sub(r'"\S+|0N|\b\d+\b', "", x) == re.sub(r'"\S+|0N|\b\d+\b', "", y) or (x, y) in dup:
                    continue
                dup.add((x, y))
                changed.append((path, lang, key[0], a, b))
                if len(changed) > MAX_CHANGED:
                    return []
        if not changed:
            return []
        rnd = random.Random(pkg + fixed)
        text = job["text"]
        base = {k: job[k] for k in ("eco", "pkg", "ids", "cwes", "date", "sev")} | {"fixed": fixed, "prev": prev}
        out = []
        for path, lang, name, a, b in changed:
            short = name.split(".")[-1]
            stem = path.rsplit("/", 1)[-1]
            hint = (len(short) > 3 and short in text) or stem in text
            out.append(base | {"kind": "pair", "lang": lang, "path": path, "name": name, "old": a, "new": b, "n": len(changed), "hint": hint})
        # обычные функции того же пакета, которых исправление не коснулось
        pool = []
        rnd.shuffle(same)
        for path, lang, t in same[:25]:
            pool += [(path, lang, c.name, c.code) for c in split(t, lang, leftovers=False) if 3 <= c.end - c.start + 1]
        rnd.shuffle(pool)
        for path, lang, name, code in pool[:12]:
            out.append(base | {"kind": "other", "lang": lang, "path": path, "name": name, "old": code})
        return out
    except Exception:
        return []


def jobs(osv: Path) -> list[dict]:
    merged: dict[tuple, dict] = {}
    for eco in ("PyPI", "npm", "Go", "RubyGems", "Maven"):
        with zipfile.ZipFile(osv / f"{eco}.zip") as z:
            for name in z.namelist():
                if name.startswith("MAL-"):  # вредоносные пакеты не нужны
                    continue
                d = json.loads(z.read(name))
                if d.get("withdrawn"):
                    continue
                cwes = d.get("database_specific", {}).get("cwe_ids") or []
                for a in d.get("affected", []):
                    if a.get("package", {}).get("ecosystem") != eco:
                        continue
                    for r in a.get("ranges", []):
                        if r["type"] == "GIT":
                            continue
                        intro = "0"
                        for ev in r["events"]:
                            intro = ev.get("introduced", intro)
                            fx = ev.get("fixed")
                            if not fx or "-0.2" in fx:  # псевдоверсии Go
                                continue
                            j = merged.setdefault((eco, a["package"]["name"], fx), {
                                "eco": eco, "pkg": a["package"]["name"], "fixed": fx, "introduced": intro, "versions": a.get("versions", []),
                                "ids": [], "cwes": [], "text": "", "date": d.get("published", ""), "sev": "",
                            })
                            j["ids"].append(d["id"])
                            j["cwes"] = sorted(set(j["cwes"]) | set(cwes))
                            j["text"] += (d.get("summary") or "") + "\n" + (d.get("details") or "")[:6000]
                            j["sev"] = d.get("database_specific", {}).get("severity") or j["sev"]
    out = [j for j in merged.values() if j["cwes"]]
    random.Random(1).shuffle(out)
    return out


def batch(js: list[dict]) -> list[list[dict]]:
    with ThreadPoolExecutor(8) as ex:
        return list(ex.map(work, js))


def main() -> None:
    osv, dest = Path(sys.argv[1]), sys.argv[2]
    todo = jobs(osv)
    if len(sys.argv) > 3:
        todo = todo[: int(sys.argv[3])]
    print("выпусков с исправлениями:", len(todo), flush=True)
    t0, done, good, pairs = time.time(), 0, 0, 0
    parts = [todo[i : i + 16] for i in range(0, len(todo), 16)]
    with mp.Pool(4) as pool, gzip.open(dest, "wt") as f:
        for res in pool.imap_unordered(batch, parts):
            for rows in res:
                done += 1
                good += bool(rows)
                for r in rows:
                    pairs += r["kind"] == "pair"
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"{done}/{len(todo)} выпусков, пригодно {good}, пар {pairs}, {time.time() - t0:.0f} с", flush=True)


if __name__ == "__main__":
    main()
