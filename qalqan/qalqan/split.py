"""Делит исходный файл на функции. Без сторонних парсеров: код может быть и на Python 2, и с ошибками."""

from __future__ import annotations

import re
from dataclasses import dataclass

LANGS = {
    ".py": "python", ".js": "js", ".jsx": "js", ".mjs": "js", ".cjs": "js", ".ts": "js", ".tsx": "js",
    ".java": "java", ".kt": "java", ".go": "go", ".rb": "ruby",
}
MAX_LINES = 120  # длиннее — делим на вложенные функции или окна


@dataclass
class Chunk:
    name: str
    start: int  # номер первой строки, с 1
    end: int
    code: str


def language(path: str) -> str | None:
    dot = path.rfind(".")
    return LANGS.get(path[dot:].lower()) if dot >= 0 else None


def mask(text: str, lang: str) -> str:
    """Заменяет строки и комментарии пробелами, чтобы скобки внутри них не мешали. Длина и переводы строк те же."""
    out = list(text)
    i, n = 0, len(text)
    prev = ""  # последний значимый символ — отличает деление от регулярного выражения в JS

    def blank(a: int, b: int) -> None:
        for k in range(a, min(b, n)):
            if out[k] != "\n":
                out[k] = " "

    while i < n:
        c = text[i]
        two = text[i : i + 2]
        if two == "//" and lang != "python":
            j = text.find("\n", i)
            j = n if j < 0 else j
            blank(i, j)
            i = j
        elif two == "/*":
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            blank(i, j)
            i = j
        elif c in "\"'`":
            triple = text[i : i + 3] == '"""' and lang == "java"
            j = i + (3 if triple else 1)
            raw = c == "`" and lang == "go"
            while j < n:
                if triple:
                    if text[j : j + 3] == '"""':
                        j += 3
                        break
                elif text[j] == "\\" and not raw:
                    j += 1
                elif text[j] == c:
                    j += 1
                    break
                elif text[j] == "\n" and c != "`":
                    break
                j += 1
            blank(i + 1, j - 1)
            i, prev = max(j, i + 1), c
        elif c == "/" and lang == "js" and (not prev or prev in "(,=:[!&|?{};+-*%~^<>\n"):
            j, cls = i + 1, False
            while j < n and text[j] != "\n":
                if text[j] == "\\":
                    j += 1
                elif text[j] == "[":
                    cls = True
                elif text[j] == "]":
                    cls = False
                elif text[j] == "/" and not cls:
                    break
                j += 1
            if j < n and text[j] == "/":
                blank(i + 1, j)
                i = j + 1
            else:
                i += 1
            prev = "/"
        else:
            if not c.isspace():
                prev = c
            i += 1
    return "".join(out)


_NOT_FUNC = re.compile(
    r"^\s*(?:\}?\s*else\b|if\b|for\b|while\b|switch\b|catch\b|try\b|do\b|with\b|finally\b|synchronized\b|select\b|class\b|interface\b"
    r"|enum\b|namespace\b|module\b|struct\b|return\s+(?:new\b|\{)|(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\b|import\b|static\s*$)"
)
_TYPE = re.compile(r"\b(?:class|interface|enum|object|record|namespace)\s+[\w$]+[^()]*$")
_NAME = [
    re.compile(r"\bfunc\b\s*(?:\([^)]*\)\s*)?([\w]+)"),
    re.compile(r"\bfunction\s*\*?\s*([\w$]+)"),
    re.compile(r"\bfun\s+(?:<[^>]*>\s*)?([\w.]+)"),
    re.compile(r"([\w$.]+)\s*[:=]\s*(?:async\s*)?(?:function\b|\(|[\w$]+\s*=>)"),
    re.compile(r"([\w$.#]+)\s*(?:<[^<>]*>)?\s*\("),
]
_PY_DEF = re.compile(r"^([ \t]*)(?:async[ \t]+)?def[ \t]+(\w+)")
_RB_DEF = re.compile(r"^([ \t]*)def[ \t]+([\w.?!=\[\]<>+*/%-]+)")


def _name(header: str) -> str:
    for r in _NAME:
        m = r.search(header)
        if m:
            return m.group(1)
    return "?"


def _braces(text: str, lang: str) -> list[tuple[str, int, int]]:
    m = mask(text, lang)
    stack: list[tuple[int, bool, str, int]] = []
    found: list[tuple[str, int, int, int]] = []  # имя, начало, конец, глубина вложенности в функции
    seg = 0  # начало «заголовка» перед скобкой
    paren = depth = 0
    segs: list[tuple[int, int]] = []
    for i, c in enumerate(m):
        if c == "(":
            paren += 1
        elif c == ")":
            paren = max(0, paren - 1)
        elif c == ";" and paren == 0:
            seg = i + 1
        elif c == "\n" and lang == "go" and paren == 0:
            seg = i + 1
        elif c == "{":
            head = m[seg:i]
            tail = head.rstrip()
            is_fn = (
                "(" in head
                and not _NOT_FUNC.match(head)
                and not _TYPE.search(head)
                and (lang != "go" or "func" in head)
                and (tail.endswith((")", "=>")) or lang in ("go", "java") or bool(re.search(r"\)\s*:\s*[^=]+$", tail)))
            ) or tail.endswith("=>")
            stack.append((seg + len(head) - len(head.lstrip()), is_fn, _name(head) if is_fn else "", depth))
            segs.append((seg, paren))
            if is_fn:
                depth += 1
            seg, paren = i + 1, 0
        elif c == "}":
            if stack:
                start, is_fn, name, d = stack.pop()
                _, paren = segs.pop()
                if is_fn:
                    depth = d
                    found.append((name, start, i + 1, d))
            seg = i + 1
    # внешние функции; слишком длинные раскрываем на вложенные
    found.sort(key=lambda f: (f[1], -f[2]))
    line_of = _line_index(text)
    out: list[tuple[str, int, int]] = []

    def take(lo: int, hi: int, items: list[tuple[str, int, int, int]]) -> None:
        k = 0
        while k < len(items):
            f = items[k]
            inner = []
            k += 1
            while k < len(items) and items[k][1] < f[2]:
                inner.append(items[k])
                k += 1
            if line_of(f[2]) - line_of(f[1]) > MAX_LINES and inner:
                take(f[1], f[2], inner)
            else:
                out.append((f[0], line_of(f[1]), line_of(f[2] - 1)))

    take(0, len(text), found)
    return out


def _line_index(text: str):
    import bisect

    nl = [i for i, c in enumerate(text) if c == "\n"]
    return lambda pos: bisect.bisect_left(nl, pos) + 1


def _indented(lines: list[str], rx: re.Pattern, ruby: bool) -> list[tuple[str, int, int]]:
    out = []
    i, n = 0, len(lines)
    while i < n:
        m = rx.match(lines[i])
        if not m:
            i += 1
            continue
        ind = len(m.group(1).expandtabs())
        start = i
        if not ruby:
            while start > 0 and lines[start - 1].strip().startswith("@") and len(lines[start - 1]) - len(lines[start - 1].lstrip()) == len(m.group(1)):
                start -= 1
        j, bal = i, 0
        # заголовок может занимать несколько строк
        while j < n:
            bal += lines[j].count("(") - lines[j].count(")")
            j += 1
            if bal <= 0:
                break
        end = j
        while j < n:
            s = lines[j]
            if s.strip():
                k = len(s.expandtabs()) - len(s.expandtabs().lstrip())
                if k <= ind and not (not ruby and s.lstrip().startswith(("#", ")", '"""', "'''"))):
                    if ruby and s.strip().startswith("end"):
                        end = j + 1
                    break
                end = j + 1
            j += 1
        out.append((m.group(2), start + 1, end))
        i = max(end, i + 1)
    return out


def split(text: str, lang: str, leftovers: bool = True) -> list[Chunk]:
    """Функции файла по порядку; leftovers — ещё и код вне функций (окнами)."""
    lines = text.split("\n")
    if lang in ("python", "ruby"):
        spans = _indented(lines, _PY_DEF if lang == "python" else _RB_DEF, lang == "ruby")
    else:
        spans = _braces(text, lang)
    out: list[Chunk] = []
    free = [True] * (len(lines) + 2)
    for name, a, b in spans:
        for k in range(a, b + 1):
            free[k] = False
        for s in range(a, b + 1, MAX_LINES):
            e = min(b, s + MAX_LINES - 1)
            if s > a and e - s < 3:
                break
            out.append(Chunk(name, s, e, "\n".join(lines[s - 1 : e])))
    if leftovers:
        k = 1
        while k <= len(lines):
            if not free[k]:
                k += 1
                continue
            e = k
            while e < len(lines) and free[e + 1] and e - k < 39:
                e += 1
            code = "\n".join(lines[k - 1 : e])
            if "(" in code or "=" in code:
                out.append(Chunk("<module>", k, e, code))
            k = e + 1
    out.sort(key=lambda c: c.start)
    return out
