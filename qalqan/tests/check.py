"""Проверка на примерах, написанных вручную: python tests/check.py [blind|dev] [level]"""

import importlib
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).parent)]
from qalqan.classes import CLASSES, NAMES  # noqa: E402
from qalqan.model import load  # noqa: E402
from qalqan.scan import scan_text  # noqa: E402

name = sys.argv[1] if len(sys.argv) > 1 else "blind"
level = sys.argv[2] if len(sys.argv) > 2 else "normal"
sets = importlib.import_module(name + "_cases")
CASES, ORDINARY = sets.CASES, getattr(sets, "ORDINARY", [])
hit = kind = clean = higher = 0
m = load()
for cls, lang, bad, good in CASES:
    a, b = scan_text(bad.strip("\n"), lang, level=level), scan_text(good.strip("\n"), lang, level=level)
    k = 1 + NAMES.index(cls)
    za, zb = m.score(bad, lang)[0], m.score(good, lang)[0]
    up = za[k + len(NAMES)] > zb[k + len(NAMES)]
    hit += bool(a)
    kind += any(f.kind == cls for f in a)
    clean += not b
    higher += up
    print(f"{'+' if a else '-'}{'+' if any(f.kind == cls for f in a) else '-'}{'+' if not b else '-'}{'+' if up else '-'} {lang:7}{CLASSES[cls]['en'][:32]:33}"
          f"{(a[0].kind + ' ' + str(a[0].confidence) + ' | ' + a[0].code[:60]) if a else '—':90}{b[0].kind + ' ' + str(b[0].confidence) if b else ''}")
n = len(CASES)
print(f"найдено {hit}/{n}, с верным классом {kind}/{n}, безопасные без тревоги {clean}/{n}, уязвимая оценена выше {higher}/{n}")
quiet = 0
for lang, code in ORDINARY:
    f = scan_text(code.strip("\n"), lang, level=level)
    quiet += not f
    if f:
        print("ложная тревога:", lang, f[0].kind, f[0].confidence, f[0].code[:70])
if ORDINARY:
    print(f"обычные функции без тревоги {quiet}/{len(ORDINARY)}")
