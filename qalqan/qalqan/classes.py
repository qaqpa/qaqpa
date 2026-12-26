"""Классы уязвимостей: группы CWE, названия и советы по исправлению (ru / en)."""

from __future__ import annotations

import re

CLASSES: dict[str, dict] = {
    "injection": {
        "cwe": [77, 78, 88, 94, 95, 96, 917, 1336, 74, 184],
        "ru": "Внедрение команд или кода",
        "en": "Command / code injection",
        "fix_ru": "Не собирайте команду или код из данных пользователя. Передавайте аргументы списком без оболочки, вместо eval используйте разбор JSON или таблицу разрешённых действий.",
        "fix_en": "Never build commands or code from user data. Pass arguments as a list without a shell; replace eval with a parser or an allow-list.",
    },
    "sqli": {
        "cwe": [89, 943, 564],
        "ru": "SQL / NoSQL-инъекция",
        "en": "SQL / NoSQL injection",
        "fix_ru": "Используйте параметризованные запросы (placeholder), а не склейку строк. Имена таблиц и полей сверяйте со списком разрешённых.",
        "fix_en": "Use parameterised queries instead of string concatenation; check identifiers against an allow-list.",
    },
    "xss": {
        "cwe": [79, 80, 83, 87, 116, 113, 93],
        "ru": "Межсайтовый скриптинг (XSS)",
        "en": "Cross-site scripting (XSS)",
        "fix_ru": "Экранируйте данные перед вставкой в HTML, используйте textContent и автоэкранирование шаблонов; HTML от пользователя очищайте санитайзером.",
        "fix_en": "Escape data before putting it into HTML, prefer textContent and auto-escaping templates; sanitise user HTML.",
    },
    "path": {
        "cwe": [22, 23, 24, 25, 29, 35, 36, 59, 61, 73, 434, 426, 427, 552, 377, 379],
        "ru": "Обход каталогов и небезопасная работа с файлами",
        "en": "Path traversal / unsafe file access",
        "fix_ru": "Приведите путь к абсолютному и проверьте, что он внутри разрешённой папки; имя загружаемого файла создавайте сами.",
        "fix_en": "Resolve the path and check it stays inside the allowed directory; generate upload file names yourself.",
    },
    "ssrf": {
        "cwe": [918, 441, 601, 610],
        "ru": "Запрос или переход по чужому адресу (SSRF, open redirect)",
        "en": "SSRF / open redirect",
        "fix_ru": "Разрешайте только адреса из списка, запрещайте внутренние IP после DNS-разрешения, перенаправляйте только на свои страницы.",
        "fix_en": "Allow only listed hosts, reject internal IPs after DNS resolution, redirect to local paths only.",
    },
    "parsing": {
        "cwe": [502, 611, 776, 91, 112],
        "ru": "Небезопасная десериализация или разбор XML",
        "en": "Unsafe deserialisation / XML parsing",
        "fix_ru": "Не применяйте pickle, yaml.load и ObjectInputStream к чужим данным: берите JSON или yaml.safe_load. В XML отключите внешние сущности и DTD.",
        "fix_en": "Do not use pickle, yaml.load or ObjectInputStream on untrusted data; use JSON or safe_load. Disable DTDs and external entities in XML.",
    },
    "proto": {
        "cwe": [1321, 915, 913, 843, 471],
        "ru": "Загрязнение прототипа и массовое присваивание",
        "en": "Prototype pollution / mass assignment",
        "fix_ru": "Отбрасывайте ключи __proto__, constructor, prototype; копируйте в объект только разрешённые поля.",
        "fix_en": "Reject the keys __proto__, constructor and prototype; copy only allow-listed fields.",
    },
    "dos": {
        "cwe": [400, 770, 1333, 835, 674, 407, 409, 405, 789, 834, 401, 476, 248, 754, 755, 369, 617, 772, 606],
        "ru": "Отказ в обслуживании (ReDoS, исчерпание ресурсов, падение)",
        "en": "Denial of service (ReDoS, resource exhaustion, crash)",
        "fix_ru": "Ограничьте размер и вложенность входных данных, добавьте тайм-ауты, упростите регулярные выражения с вложенными повторениями.",
        "fix_en": "Limit input size and nesting, add timeouts, simplify regular expressions with nested quantifiers.",
    },
    "access": {
        "cwe": [287, 284, 285, 862, 863, 306, 352, 639, 269, 266, 276, 288, 290, 294, 304, 305, 307, 346, 384, 613, 640, 732, 942, 1385, 697, 670, 1390, 281, 250, 668, 749, 440, 693, 807, 345],
        "ru": "Нет проверки прав или входа",
        "en": "Missing or broken access control",
        "fix_ru": "Проверяйте вход и права на сервере в каждом обработчике, сверяйте владельца записи, добавьте защиту от CSRF.",
        "fix_en": "Check authentication and permissions on the server in every handler, verify ownership, add CSRF protection.",
    },
    "crypto": {
        "cwe": [327, 326, 328, 330, 331, 335, 338, 347, 295, 297, 310, 311, 319, 208, 203, 259, 321, 325, 354, 916, 798, 1188, 1392, 522, 256, 257, 312, 323, 329],
        "ru": "Слабая криптография или секреты в коде",
        "en": "Weak cryptography / hard-coded secrets",
        "fix_ru": "Секреты храните в переменных окружения, пароли хешируйте bcrypt/argon2, токены создавайте криптографическим генератором, проверку TLS не отключайте.",
        "fix_en": "Keep secrets in environment variables, hash passwords with bcrypt/argon2, use a CSPRNG for tokens, never disable TLS checks.",
    },
    "leak": {
        "cwe": [200, 201, 209, 212, 213, 215, 497, 532, 538, 540, 598, 359, 117, 524, 525],
        "ru": "Утечка данных (логи, ошибки, ответы)",
        "en": "Information exposure (logs, errors, responses)",
        "fix_ru": "Не отдавайте клиенту текст исключений и лишние поля, не пишите в журнал пароли и токены.",
        "fix_en": "Do not return exception text or extra fields to clients; never log passwords or tokens.",
    },
}
NAMES = list(CLASSES)

# Без этих слов в функции класс невозможен: такая находка — ошибка модели, её не показываем
NEEDS = {
    "sqli": re.compile(r"\b(select|insert|update|delete|where|from|order|query|sql|execute|find|filter|aggregate|raw|db)\b|quer|sql|\$where", re.I),
    "xss": re.compile(r"html|<[a-z/!]|render|write|send|escape|sanitiz|script|markup|template|header|dom|href|url|title|print", re.I),
    "parsing": re.compile(r"xml|yaml|pickle|marshal|seriali|readObject|parse|load|decode|unpack|sax|stax|xpath|xslt", re.I),
    "ssrf": re.compile(r"http|url|uri|host|fetch|request|redirect|location|client|proxy|download|webhook", re.I),
    "path": re.compile(r"file|path|dir|zip|tar|upload|open|read|write|entry|asset|static|symlink|temp|tmp", re.I),
    "crypto": re.compile(r"hash|md5|sha|crypt|cipher|random|token|secret|passw|key|tls|ssl|cert|verif|jwt|sign|nonce|hmac|digest|compare|trust", re.I),
}
_BY_CWE = {c: i for i, k in enumerate(NAMES) for c in CLASSES[k]["cwe"]}


def groups(cwes: list[str]) -> list[int]:
    """Номера классов для списка вида ["CWE-79", …]. Общие CWE-20/CWE-1284 и подобные класса не дают."""
    return sorted({_BY_CWE[int(c[4:])] for c in cwes if c.startswith("CWE-") and c[4:].isdigit() and int(c[4:]) in _BY_CWE})
