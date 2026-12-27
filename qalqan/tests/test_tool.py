"""Проверка самого инструмента: python tests/test_tool.py"""

import json
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qalqan.__main__ import main, sarif  # noqa: E402
from qalqan.scan import scan  # noqa: E402
from qalqan.server import Handler  # noqa: E402
from qalqan.split import split  # noqa: E402

BAD = 'def find(db, name):\n    q = "SELECT * FROM users WHERE name = \'" + name + "\'"\n    return db.execute(q).fetchall()\n'
GOOD = 'def add(a, b):\n    total = a + b\n    return total\n'


def test_split():
    js = "const a = 1;\napp.get('/x', (req, res) => {\n  const s = '}';\n  res.send(s);\n});\nclass A { go(x) { return x; } }\n"
    assert [(c.name, c.start, c.end) for c in split(js, "js", False)] == [("app.get", 2, 5), ("go", 6, 6)]
    assert [(c.name, c.start, c.end) for c in split(BAD + GOOD, "python", False)] == [("find", 1, 3), ("add", 4, 6)]
    for lang in ("python", "js", "java", "go", "ruby"):  # битый код не должен ронять разбор
        for junk in ("", "{{{{", "}}}}", "((((", "'", '"""', "def", "/*", "`${`", "\\"):
            split(junk, lang)


def test_scan():
    with tempfile.TemporaryDirectory() as d:
        Path(d, "bad.py").write_text(BAD)
        Path(d, "good.py").write_text(GOOD)
        Path(d, "node_modules").mkdir()
        Path(d, "node_modules", "x.py").write_text(BAD)
        found = scan([d])
        assert [Path(f.file).name for f in found] == ["bad.py"], found
        assert found[0].kind == "sqli" and found[0].line in (2, 3)
        json.dumps(sarif(found))
        assert main(["scan", d, "--fail-on", "low"]) == 1
        assert main(["scan", str(Path(d, "good.py")), "--fail-on", "low"]) == 0
        assert main(["scan", str(Path(d, "nope"))]) == 2


def test_server():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}"

    def post(body: bytes) -> tuple[int, dict]:
        try:
            with urllib.request.urlopen(urllib.request.Request(url + "/scan", body)) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    assert json.load(urllib.request.urlopen(url + "/health"))["ok"]
    code, out = post(json.dumps({"code": BAD, "lang": "python"}).encode())
    assert code == 200 and out["findings"][0]["kind"] == "sqli"
    code, out = post(json.dumps({"files": {"a.py": BAD, "b.txt": "x"}, "ui": "en"}).encode())
    assert code == 200 and out["findings"][0]["file"] == "a.py"
    for junk in (b"[]", b"{", b'{"code": 1, "lang": "js"}', b'{"code": "x", "lang": "cobol"}', b'{"files": 3}'):
        assert post(junk)[0] == 400, junk
    srv.shutdown()


if __name__ == "__main__":
    test_split()
    test_scan()
    test_server()
    print("все проверки пройдены")
