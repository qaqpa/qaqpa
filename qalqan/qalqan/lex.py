"""Превращает код в последовательность токенов для модели. Комментарии выбрасываются: в них бывает «fix CVE-…»."""

from __future__ import annotations

import re

_TOKEN = re.compile(
    r"""(?P<com>//[^\n]*|/\*.*?\*/|\#(?![\{!])[^\n]*)
      |(?P<doc>\"\"\".*?\"\"\"|'''.*?''')
      |(?P<str>[rbuf]{0,2}"(?:\\.|[^"\\\n])*"|[rbuf]{0,2}'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)
      |(?P<id>[A-Za-z_$@][\w$]*)
      |(?P<num>\d[\w.]*)
      |(?P<op>=>|===|!==|==|!=|<=|>=|&&|\|\||\+=|\?\.|\?\?|::|:=|->|<<|>>|\.\.\.|[^\s\w])
      |(?P<nl>\n)""",
    re.S | re.X,
)
_PARTS = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+")
_STR_PARTS = re.compile(r"[A-Za-z]+|\d+|\$\{|#\{|%[sdrvq]|\.\./|\.\.|://|[^\sA-Za-z\d]")
STR_LIMIT = 24


def _words(s: str) -> list[str]:
    return [p.lower()[:14] for p in _PARTS.findall(s)]


def lex(code: str, lang: str) -> list[tuple[str, int]]:
    """Токены и номер строки (с 0) каждого. Слова внутри строковых литералов помечены кавычкой."""
    out: list[tuple[str, int]] = []
    line = 0
    for m in _TOKEN.finditer(code):
        kind, s = m.lastgroup, m.group()
        if kind == "com" and s.startswith("//") and lang in ("python",):
            out.append(("//", line))  # целочисленное деление; остаток строки не разбираем
        elif kind == "com" and s[0] == "#" and lang not in ("python", "ruby"):
            pass
        elif kind == "id":
            w = _words(s)
            if w:
                out.extend((x, line) for x in w)
                if len(w) > 1:
                    out.append(("_", line))  # конец составного имени
        elif kind == "num":
            out.append((s if len(s) < 3 else "0N", line))
        elif kind == "op":
            out.append((s, line))
        elif kind == "str":
            out.append(('"', line))
            body = s.strip("rbuf")[1:-1]
            for p in _STR_PARTS.findall(body)[:STR_LIMIT]:
                out.append((('"' + p.lower()[:14]), line))
            if s[0] in "f`" and "{" in body:
                # выражения внутри шаблонной строки — это тоже код
                out.append(("<fmt>", line))
                for e in re.findall(r"\{([^{}]{1,80})\}", body)[:6]:
                    out.extend((x, line) for x in _words(e))
            out.append(("'", line))
        line += s.count("\n")
    return out


def fingerprint(code: str, lang: str) -> str:
    """Одинаковый код с разными отступами и комментариями даёт одинаковый отпечаток."""
    return " ".join(t for t, _ in lex(code, lang))
