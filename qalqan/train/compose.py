"""Составные учебные ошибки: способ собрать строку × опасный вызов × библиотека. Дополняет шаблоны из synth.py."""

from __future__ import annotations

import random

COL = "id name email login city phone title status grade subject category owner_id price date rating".split()
TAB = "users pupils orders products lessons messages games teams results books events posts comments invoices tickets".split()
CMD = ["ping -c 1", "convert", "ffmpeg -i", "ls -la", "tar xzf", "unzip", "git clone", "nslookup", "wkhtmltopdf", "du -sh", "cat", "youtube-dl", "grep -r foo", "rm -rf", "zip -r out.zip", "whois"]
DIRS = ["uploads", "files", "static/img", "data", "docs", "/var/www/media", "reports", "avatars", "./public", "music"]
SECRET_NAMES = ["api_key", "secret_key", "token", "password", "db_password", "access_token", "jwt_secret", "bot_token", "private_key", "auth_token"]


def build(lang: str, before: str, v: str, after: str, r: random.Random) -> str:
    """Склейка before + v + after разными способами."""
    q = '"' if "'" in before + after or r.random() < 0.6 or lang in ("java", "go") else "'"
    tail = f" + {q}{after}{q}" if after else ""
    ways = [f"{q}{before}{q} + {v}{tail}"]
    if lang == "python":
        ways += [f'f"{before}{{{v}}}{after}"'] * 2 + [f'"{before}{{}}{after}".format({v})', f'"{before}%s{after}" % {v}', f'"{before}" + str({v}){tail}']
    elif lang == "js":
        ways += [f"`{before}${{{v}}}{after}`"] * 3
    elif lang == "java":
        ways += [f'String.format("{before}%s{after}", {v})', f'"{before}" + {v}.trim(){tail}']
    elif lang == "go":
        ways += [f'fmt.Sprintf("{before}%s{after}", {v})'] * 2
    else:
        ways = [f'"{before}#{{{v}}}{after}"'] * 3 + ways
    return r.choice(ways)


def assign(lang: str, name: str, expr: str) -> str:
    return {"python": f"{name} = {expr}", "ruby": f"{name} = {expr}", "go": f"{name} := {expr}", "java": f"String {name} = {expr};", "js": f"const {name} = {expr};"}[lang]


def join(lang: str, *parts: str) -> str:
    return ("\n" + {"python": "    ", "js": "  ", "java": "    ", "go": "\t", "ruby": "    "}[lang]).join(p for p in parts if p)


def staged(lang: str, expr: str, sink: str, names: list[str], r: random.Random) -> str:
    """Либо сразу sink(expr), либо сначала в переменную."""
    if r.random() < 0.5:
        return sink.replace("@", expr)
    n = r.choice(names)
    return join(lang, assign(lang, n, expr), sink.replace("@", n))


def sql(lang, v, r):
    c, c2, t = r.choice(COL), r.choice(COL), r.choice(TAB)
    kw = (lambda s: s.lower()) if r.random() < 0.3 else (lambda s: s)
    quote = r.choice(["'", "'", ""])
    head = r.choice([f"SELECT * FROM {t} WHERE {c} = ", f"SELECT {c2}, {c} FROM {t} WHERE {c} = ", f"DELETE FROM {t} WHERE {c} = ", f"UPDATE {t} SET {c2} = 1 WHERE {c} = ", f"SELECT COUNT(*) FROM {t} WHERE active = 1 AND {c} = ", f"SELECT * FROM {t} WHERE {c} LIKE "])
    end = r.choice(["", "", f" ORDER BY {c2}", " LIMIT 1", f" ORDER BY {c2} DESC LIMIT 10"])
    if head.startswith(("DEL", "UPD")):
        end = ""
    if "LIKE" in head:
        quote = "'"
    a, b = kw(head) + quote, quote + kw(end)
    ph = kw(head) + "{}" + kw(end)
    pct = "%" if "LIKE" in head else ""
    if pct:
        a, b = a + "%", "%" + b
    names = ["sql", "query", "q", "stmt", "request_sql"]
    if lang == "python":
        s = r.choice(["cur.execute({})", "cursor.execute({})", "conn.execute({}).fetchall()", "db.execute({}).fetchone()", "db.session.execute(text({}))", "rows = con.execute({}).fetchall()", "c.execute({})", "pd.read_sql({}, engine)", "return db.engine.execute({})"])
        x = build(lang, a, v, b, r) if not pct or r.random() < 0.6 else f'"{a}" + {v} + "{b}"'
        if pct and " % " in x:
            x = f'"{a}" + {v} + "{b}"'
        p = r.choice(["?", "%s"])
        good = s.replace("{}", '"' + ph.format(p) + '", ' + r.choice([f"({v},)", f"[{v}]"]), 1).replace("text(", "").replace("))", ")") if "text" not in s else f'db.session.execute(text("{ph.format(":x")}"), {{"x": {v}}})'
        return staged(lang, x, s.replace("{}", "@"), names, r), good
    if lang == "js":
        s = r.choice(["const rows = await db.query({});", "const [rows] = await pool.query({});", "connection.query({}, callback);", "db.all({}, (err, rows) => done(err, rows));", "db.get({}, done);", "const result = await client.query({});", "return knex.raw({});", "await conn.execute({});", "const list = await sequelize.query({});"])
        good = s.replace("{}", "'" + ph.format("?").replace("'", "") + f"', [{v}]")
        return staged(lang, build(lang, a, v, b, r), s.replace("{}", "@"), names, r), good
    if lang == "java":
        s = r.choice(["ResultSet rs = stmt.executeQuery({});", "stmt.executeUpdate({});", "return jdbc.queryForList({});", "jdbcTemplate.update({});", "Cursor cur = db.rawQuery({}, null);", "db.execSQL({});", "Query query1 = em.createNativeQuery({});", "stmt.execute({});"])
        good = {"db.r": f'Cursor cur = db.rawQuery("{ph.format("?")}", new String[]{{{v}}});', "Curs": f'Cursor cur = db.rawQuery("{ph.format("?")}", new String[]{{{v}}});', "retu": f'return jdbc.queryForList("{ph.format("?")}", {v});', "jdbc": f'jdbcTemplate.update("{ph.format("?")}", {v});', "db.e": f'db.execSQL("{ph.format("?")}", new Object[]{{{v}}});'}.get(s[:4]) or join(lang, f'PreparedStatement ps = conn.prepareStatement("{ph.format("?")}");', f"ps.setString(1, {v});", "ResultSet rs = ps.executeQuery();")
        x = build(lang, a, v, b, r)
        return staged(lang, f'"{a}" + {v} + "{b}"' if pct else x, s.replace("{}", "@"), names, r), good
    if lang == "go":
        s = r.choice(["rows, err := db.Query({})", "row := db.QueryRow({})", "_, err := s.db.Exec({})", "rows, err := tx.QueryContext(ctx, {})", "err := db.Raw({}).Scan(&out).Error", "err := s.DB.Select(&out, {})"])
        x = f'"{a}" + {v} + "{b}"' if pct else build(lang, a, v, b, r)
        return staged(lang, x, s.replace("{}", "@"), names, r), s.replace("{}", '"' + ph.format("$1") + f'", {v}')
    m = t[:-1].title()
    s = r.choice([m + ".where({})", m + ".find_by_sql({})", "ActiveRecord::Base.connection.execute({})", "DB[{}].all", m + ".order({})", "connection.select_all({})"])
    x = build(lang, f"{c} = {quote}", v, quote, r) if "where" in s or "order" in s else build(lang, a, v, b, r)
    return staged(lang, x, s.replace("{}", "@"), names, r), r.choice([f"{m}.where({c}: {v})", f'{m}.where("{c} = ?", {v})', f"{m}.find_by({c}: {v})"])


def shell(lang, v, r):
    c = r.choice(CMD)
    end = r.choice(["", "", " out.png", " > /tmp/out.txt", " | head -5"])
    x = build(lang, c + " ", v, end, r)
    arr = c.split() + ["@V"] + ([end.strip()] if end.strip().endswith("png") else [])
    names = ["cmd", "command", "line", "shell_cmd"]
    lst = lambda q: ", ".join(v if a == "@V" else q + a + q for a in arr)  # noqa: E731
    if lang == "python":
        s = r.choice(["os.system(@)", "os.popen(@).read()", "subprocess.run(@, shell=True)", "subprocess.call(@, shell=True)", "out = subprocess.check_output(@, shell=True)", "subprocess.Popen(@, shell=True, stdout=PIPE)", "out = subprocess.getoutput(@)", 'subprocess.run(["sh", "-c", @])', "await asyncio.create_subprocess_shell(@)"])
        return staged(lang, x, s, names, r), f"subprocess.run([{lst(chr(34))}], {r.choice(['check=True', 'timeout=20', 'capture_output=True'])})"
    if lang == "js":
        s = r.choice(["exec(@, cb);", "child_process.exec(@, (err, out) => res.send(out));", "execSync(@);", "const out = require('child_process').execSync(@).toString();", "spawn(@, { shell: true });", "await execAsync(@);", "cp.exec(@);", "spawn('bash', ['-c', @]);"])
        return staged(lang, x, s, names, r), r.choice(["execFile", "spawn"]) + f"('{arr[0]}', [{', '.join(v if a == '@V' else chr(39) + a + chr(39) for a in arr[1:])}]);"
    if lang == "java":
        s = r.choice(["Process p = Runtime.getRuntime().exec(@);", 'Runtime.getRuntime().exec(new String[]{"sh", "-c", @});', 'new ProcessBuilder("bash", "-c", @).start();', "runtime.exec(@);"])
        return staged(lang, x, s, names, r), f"Process p = new ProcessBuilder({lst(chr(34))}).start();"
    if lang == "go":
        s = r.choice(['out, err := exec.Command("sh", "-c", @).Output()', 'cmd := exec.Command("bash", "-c", @)', 'err := exec.CommandContext(ctx, "/bin/sh", "-c", @).Run()'])
        return staged(lang, x, s, ["line", "script", "full"], r), f"out, err := exec.Command({lst(chr(34))}).Output()"
    s = r.choice(["system(@)", "exec(@)", "IO.popen(@).read", "Open3.capture2(@)", "out = %x(" + c + " #{" + v + "})", "spawn(@)"])
    return staged(lang, x, s, names, r), f"system({lst(chr(34))})"


def path(lang, v, r):
    d = r.choice(DIRS)
    names = ["path", "full", "target", "file_path" if lang in ("python", "ruby") else "filePath", "fname"]
    x = build(lang, d + "/", v, r.choice(["", "", ".txt", ".json"]), r)
    if lang == "python":
        x = r.choice([x, f'os.path.join("{d}", {v})', f"os.path.join(BASE_DIR, {v})", f'os.path.join(app.root_path, "{d}", {v})', f'Path("{d}") / {v}'])
        s = r.choice(["return open(@).read()", 'data = open(@, "rb").read()', "return send_file(@)", "os.remove(@)", 'with open(@) as fh:\n        text = fh.read()', "shutil.rmtree(@)", 'return FileResponse(open(@, "rb"))', "img = Image.open(@)", 'with open(@, "wb") as fh:\n        fh.write(body)'])
        g = r.choice([f'os.path.join("{d}", secure_filename({v}))', f'os.path.join("{d}", os.path.basename({v}))', f'safe_join("{d}", {v})', f'os.path.join("{d}", f"{{int({v})}}.txt")', f'os.path.join("{d}", FILES[{v}])'])
    elif lang == "js":
        x = r.choice([x, f"path.join(__dirname, '{d}', {v})", f"path.resolve('{d}', {v})", f"__dirname + '/{d}/' + {v}", f"path.join(ROOT, {v})"])
        s = r.choice(["fs.readFile(@, 'utf8', cb);", "const buf = fs.readFileSync(@);", "res.sendFile(@);", "fs.createReadStream(@).pipe(res);", "fs.unlinkSync(@);", "await fs.promises.writeFile(@, data);", "res.download(@);", "const text = await readFile(@, 'utf8');"])
        g = r.choice([f"path.join('{d}', path.basename({v}))", f"path.join('{d}', FILES[{v}])", f"path.join('{d}', `${{Number({v})}}.txt`)", f"safeJoin(ROOT, {v})"])
    elif lang == "java":
        x = r.choice([x, f'BASE_DIR + "/" + {v}', f'BASE + {v}'])
        s = r.choice(["return new FileInputStream(@);", "File file = new File(@);\n    return readAll(file);", "return Files.readAllBytes(Paths.get(@));", "new File(@).delete();", "Files.copy(in, Paths.get(@));", "return new FileReader(@);"])
        g = r.choice([f'BASE + new File({v}).getName()', f'BASE + "/" + FILES.get({v})', f'BASE + "/" + Integer.parseInt({v}) + ".txt"'])
    elif lang == "go":
        x = r.choice([x, f'filepath.Join("{d}", {v})', f"filepath.Join(baseDir, {v})", f'baseDir + "/" + {v}'])
        s = r.choice(["data, err := os.ReadFile(@)", "f, err := os.Open(@)", "http.ServeFile(w, r, @)", "err := os.Remove(@)", "f, err := os.Create(@)"])
        g = r.choice([f'filepath.Join("{d}", filepath.Base({v}))', f"filepath.Join(baseDir, files[{v}])"])
    else:
        x = r.choice([x, f'File.join("{d}", {v})', f'Rails.root.join("{d}", {v})'])
        s = r.choice(["File.read(@)", "send_file(@)", "File.open(@, 'rb').read", "File.delete(@)", "IO.read(@)"])
        g = f'File.join("{d}", File.basename({v}))'
    if lang == "java":
        names = ["location", "fullName", "target"]
    return staged(lang, x, s, names, r), s.replace("@", g)


def web(lang, v, r):
    """Запрос по адресу пользователя."""
    x = r.choice([v, v, build(lang, "http://", v, r.choice(["", "/api"]), r)])
    host = "https://api.example.com/" + r.choice(TAB)
    if lang == "python":
        s = r.choice(["resp = requests.get(@)", "return requests.get(@, timeout=5).content", "r = requests.post(@, json=data)", "html = urlopen(@).read()", "r = httpx.get(@)", "r = await client.get(@)", "urllib.request.urlretrieve(@, 'tmp.jpg')", "resp = requests.request('GET', @, headers=headers)"])
        g = r.choice([f'"{host}"', f'"{host}/" + quote({v}, safe="")', f"SERVICES[{v}]"])
    elif lang == "js":
        s = r.choice(["const r = await fetch(@);", "const { data } = await axios.get(@);", "const page = await axios.post(@, body);", "http.get(@, (up) => up.pipe(res));", "request(@).pipe(res);", "const page = await got(@).text();", "await page.goto(@);", "const r = await needle('get', @);"])
        g = r.choice([f"'{host}'", f"`{host}/${{encodeURIComponent({v})}}`", f"SERVICES[{v}]"])
    elif lang == "java":
        s = r.choice(["InputStream in = new URL(@).openStream();", "return restTemplate.getForObject(@, String.class);", "HttpURLConnection c = (HttpURLConnection) new URL(@).openConnection();", "Request req = new Request.Builder().url(@).build();", "return Jsoup.connect(@).get();"])
        g = r.choice([f'"{host}"', f"SERVICES.get({v})"])
    elif lang == "go":
        s = r.choice(["resp, err := http.Get(@)", 'req, err := http.NewRequest("GET", @, nil)', "resp, err := client.Get(@)", 'resp, err := http.Post(@, "application/json", body)'])
        g = r.choice([f'"{host}"', f"services[{v}]"])
    else:
        s = r.choice(["Net::HTTP.get(URI(@))", "HTTParty.get(@)", "URI.open(@).read", "Faraday.get(@)", "RestClient.get(@)"])
        g = f'"{host}"'
    return staged(lang, x, s, ["target", "address", "endpoint", "link"], r) if x != v else s.replace("@", v), s.replace("@", g)


def page(lang, v, r):
    """HTML из данных пользователя."""
    a, b = r.choice([("<h1>", "</h1>"), ("<p>Hello, ", "!</p>"), ("<li>", "</li>"), ("<div class='card'>", "</div>"), ("<b>", "</b>"), ("<td>", "</td>"), ("<h2>Results for ", "</h2>"), ("<span>", "</span>"), ("<a href='/u'>", "</a>")])
    f = r.choice([v, v, f"{v}.name" if lang != "python" else f"{v}"])
    x = build(lang, a, f, b, r)
    if lang == "python":
        s = r.choice(["return @", "return HttpResponse(@)", "return Markup(@)", "return make_response(@)", "return HTMLResponse(@)", "return mark_safe(@)", "self.wfile.write((@).encode())"])
        e = r.choice(["escape", "html.escape", "bleach.clean"])
        return staged(lang, x, s, ["html_text", "content", "body", "page"], r), s.replace("@", build(lang, a, f"{e}({f})", b, r))
    if lang == "js":
        s = r.choice(["el.innerHTML = @;", "list.innerHTML += @;", "document.getElementById('box').innerHTML = @;", "res.send(@);", "$('#list').append(@);", "document.write(@);", "container.insertAdjacentHTML('beforeend', @);", "res.end(@);", "box.outerHTML = @;", "$('.name').html(@);", "document.querySelector('.out').innerHTML = @;"])
        e = r.choice(["escapeHtml", "DOMPurify.sanitize", "_.escape", "he.encode"])
        good = s.replace("@", build(lang, a, f"{e}({f})", b, r))
        if "innerHTML = " in s and r.random() < 0.6:
            good = s.replace("innerHTML", "textContent").replace("@", f)
        return staged(lang, x, s, ["html", "row", "markup", "body"], r), good
    if lang == "java":
        s = r.choice(["out.println(@);", "response.getWriter().println(@);", "resp.getWriter().write(@);", "return ResponseEntity.ok().contentType(MediaType.TEXT_HTML).body(@);"])
        return staged(lang, x, s, ["html", "body"], r), s.replace("@", build(lang, a, f"Encode.forHtml({v})", b, r))
    if lang == "go":
        s = r.choice(["w.Write([]byte(@))", "fmt.Fprint(w, @)", "io.WriteString(w, @)", "c.Data(200, \"text/html\", []byte(@))"])
        return staged(lang, x, s, ["page", "body"], r), s.replace("@", build(lang, a, f"html.EscapeString({v})", b, r))
    s = r.choice(["raw(@)", "render html: @.html_safe", "(@).html_safe", "content << @.html_safe"])
    return staged(lang, x, s, ["html", "body"], r), r.choice([f"content_tag(:p, {v})", "render plain: " + v, f'"{a}#{{h({v})}}{b}".html_safe'])


def secret(lang, v, r):
    n = r.choice(SECRET_NAMES)
    abc = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ0123456789"
    val = r.choice(["", "", "sk-", "Bearer ", "ghp_", "xoxb-", "pass", "qwerty", "admin", "super", "123456:"]) + "".join(r.choices(abc, k=r.randint(6, 34)))
    camel = "".join(p.title() if i else p for i, p in enumerate(n.split("_")))
    up, env = n.upper(), n.upper()
    use = r.random()
    if lang == "python":
        name = r.choice([n, up])
        a, g = f'{name} = "{val}"', r.choice([f'{name} = os.environ["{env}"]', f'{name} = os.getenv("{env}")', f"{name} = settings.{env}"])
        tail = r.choice([f"client = Client({name})", f'headers = {{"Authorization": {name}}}', f"bot = telebot.TeleBot({name})", f"token = jwt.encode(payload, {name}, algorithm='HS256')", f"conn = connect(host, 'root', {name})"])
        if use < 0.3:
            call = r.choice(["client = Client({}={})", "db = pymysql.connect(host='db', user='root', {}={})", "return Service({}={})"])
            return call.format(n, f'"{val}"'), call.format(n, f'os.environ["{env}"]')
    elif lang == "js":
        name = r.choice([camel, up])
        a, g = f"const {name} = '{val}';", r.choice([f"const {name} = process.env.{env};", f"const {name} = config.get('{n}');"])
        tail = r.choice([f"const client = new Client({name});", f"const headers = {{ Authorization: {name} }};", f"const token1 = jwt.sign(payload, {name});", f"const bot = new Telegraf({name});"])
        if use < 0.3:
            call = r.choice(["const client = new Client({{ {}: {} }});", "const conn = mysql.createConnection({{ user: 'root', {}: {} }});", "app.use(session({{ {}: {} }}));"])
            return call.format(camel, f"'{val}'"), call.format(camel, f"process.env.{env}")
    elif lang == "java":
        name = r.choice([camel, up])
        a, g = f'String {name} = "{val}";', f'String {name} = System.getenv("{env}");'
        tail = r.choice([f"Client client = new Client({name});", f'request.addHeader("Authorization", {name});', f'Connection c = DriverManager.getConnection(url, "root", {name});', f"return Jwts.builder().signWith(HS256, {name}).compact();"])
    elif lang == "go":
        a, g = f'{camel} := "{val}"', f'{camel} := os.Getenv("{env}")'
        tail = r.choice([f"client := NewClient({camel})", f'req.Header.Set("Authorization", {camel})', f"signed, err := t.SignedString([]byte({camel}))"])
    else:
        a, g = f'{n} = "{val}"', f'{n} = ENV["{env}"]'
        tail = r.choice([f"client = Client.new({n})", f"JWT.encode(payload, {n})"])
    return join(lang, a, tail), join(lang, g, tail)


def weak(lang, v, r):
    """Слабые хеши паролей и предсказуемые токены."""
    n = r.choice(["token", "code", "session_id", "reset_key", "otp", "secret", "password_reset"])
    camel = "".join(p.title() if i else p for i, p in enumerate(n.split("_")))
    pw = r.choice([v, "password", "pwd", "pass1"])
    use = r.random() < 0.5
    if lang == "python":
        if use:
            h = r.choice(["md5", "sha1", "sha256", "md5"])
            s = r.choice(["user.password = {}", "return {} == user.password_hash", "db.save(login, {})", "password_hash = {}", "return {}"])
            return s.format(f"hashlib.{h}({pw}.encode()).hexdigest()") + ("\n    user.password_hash = password_hash" if s.startswith("password_hash") else ""), r.choice([f"user.password = bcrypt.hashpw({pw}.encode(), bcrypt.gensalt())", f"return bcrypt.checkpw({pw}.encode(), user.password_hash)", f"db.save(login, generate_password_hash({pw}))", f"return PasswordHasher().hash({pw})"])
        g = r.choice(["str(random.randint(100000, 999999))", "random.getrandbits(64)", "''.join(random.choices(string.ascii_letters, k=20))", "str(time.time())", "random.random()", "uuid.uuid1().hex"])
        return f"{n} = {g}\n    send_{n}(user, {n})", f"{n} = {r.choice(['secrets.token_hex(16)', 'secrets.token_urlsafe()', 'str(secrets.randbelow(10**6))'])}\n    send_{n}(user, {n})"
    if lang == "js":
        if use:
            h = r.choice(["md5", "sha1", "sha256"])
            s = r.choice(["user.password = {};", "return {} === user.passwordHash;", "await db.saveUser(login, {});", "const passwordHash = {};"])
            return s.format(r.choice([f"crypto.createHash('{h}').update({pw}).digest('hex')", f"{h}({pw})", f"CryptoJS.{h.upper()}({pw}).toString()"])), r.choice([f"user.password = await bcrypt.hash({pw}, 10);", f"return bcrypt.compare({pw}, user.passwordHash);", f"await db.saveUser(login, await argon2.hash({pw}));"])
        g = r.choice(["Math.random().toString(36).substring(2)", "Math.floor(Math.random() * 1000000)", "Date.now().toString(36)", "String(Math.random()).slice(2, 8)", "'s' + Math.random()"])
        return f"const {camel} = {g};\n  await saveToken(user.id, {camel});", f"const {camel} = {r.choice(['crypto.randomUUID()', 'randomBytes(16).toString(' + chr(39) + 'hex' + chr(39) + ')', 'nanoid(32)', 'crypto.randomInt(1000000)'])};\n  await saveToken(user.id, {camel});"
    if lang == "java":
        if use:
            h = r.choice(["MD5", "SHA-1", "SHA1", "SHA-256"])
            return f'MessageDigest digest = MessageDigest.getInstance("{h}");\n    user.setPassword(toHex(digest.digest({pw}.getBytes())));', f"user.setPassword(passwordEncoder.encode({pw}));"
        return f"Random random = new Random();\n    String {camel} = {r.choice(['Integer.toString(random.nextInt(999999))', 'Long.toHexString(random.nextLong())', 'String.valueOf(Math.random())'])};", f"SecureRandom random = new SecureRandom();\n    String {camel} = new BigInteger(130, random).toString(32);"
    if lang == "go":
        if use:
            h = r.choice(["md5", "sha1"])
            return f"user.Password = fmt.Sprintf(\"%x\", {h}.Sum([]byte({pw})))", f"hash, err := bcrypt.GenerateFromPassword([]byte({pw}), bcrypt.DefaultCost)\n\tuser.Password = string(hash)"
        return f"{camel} := strconv.Itoa(rand.Intn(1000000))", f"{camel} := uuid.NewString()"
    if use:
        return f"user.password = Digest::{r.choice(['MD5', 'SHA1'])}.hexdigest({pw})", f"user.password_digest = BCrypt::Password.create({pw})"
    return f"{n} = rand(1000000).to_s", f"{n} = SecureRandom.hex(16)"


def owner(lang, v, r):
    """Изменение или выдача чужой записи без проверки прав."""
    m = r.choice(TAB)[:-1].title()
    i = r.choice([v, v + "_id" if lang in ("python", "ruby") else v + "Id"])
    if lang == "python":
        op = r.choice(["db.session.delete(obj)\n    db.session.commit()", "obj.title = request.form['title']\n    db.session.commit()", "return jsonify(obj.to_dict())", "obj.delete()"])
        get = r.choice([f"obj = {m}.query.get({i})", f"obj = {m}.objects.get(pk={i})", f"obj = db.session.get({m}, {i})"])
        return join(lang, get, op), join(lang, get, r.choice(["if obj.user_id != current_user.id:\n        abort(403)", "if obj.owner != request.user:\n        raise PermissionDenied"]), op)
    if lang == "js":
        op = r.choice([("await {m}.findByIdAndDelete({i});", "await {m}.findOneAndDelete({{ _id: {i}, owner: req.user.id }});"), ("await {m}.updateOne({{ _id: {i} }}, req.body);", "await {m}.updateOne({{ _id: {i}, userId: req.user.id }}, {{ title: req.body.title }});"), ("await {m}.destroy({{ where: {{ id: {i} }} }});", "await {m}.destroy({{ where: {{ id: {i}, userId: req.session.userId }} }});"), ("const doc1 = await {m}.findById({i});\n  res.json(doc1);", "const doc1 = await {m}.findById({i});\n  if (!doc1 || doc1.owner !== req.user.id) return res.sendStatus(403);\n  res.json(doc1);")])
        return op[0].format(m=m, i=i), op[1].format(m=m, i=i)
    if lang == "java":
        return r.choice([f"repository.deleteById({i});", f"{m} item1 = repository.findById({i}).orElseThrow();\n    return item1;"]), f"{m} item1 = repository.findById({i}).orElseThrow();\n    if (!item1.getOwner().equals(principal.getName())) throw new AccessDeniedException(\"no\");\n    repository.delete(item1);"
    if lang == "go":
        return f'_, err := db.Exec("DELETE FROM {m.lower()}s WHERE id = $1", {i})', f'_, err := db.Exec("DELETE FROM {m.lower()}s WHERE id = $1 AND user_id = $2", {i}, currentUser(r).ID)'
    return r.choice([f"{m}.find({i}).destroy", f"{m}.find({i}).update(params[:data])"]), r.choice([f"current_user.{m.lower()}s.find({i}).destroy", f"authorize({m}.find({i})).destroy"])


def unpack(lang, v, r):
    if lang == "python":
        a = r.choice([f"pickle.loads({v})", f"pickle.load(open({v}, 'rb'))", f"pickle.loads(base64.b64decode({v}))", f"yaml.load({v})", f"yaml.unsafe_load({v})", f"marshal.loads({v})", f"jsonpickle.decode({v})", f"dill.loads({v})", f"torch.load({v}, weights_only=False)", f"etree.parse({v}, etree.XMLParser(resolve_entities=True))"])
        n = r.choice(["data", "state", "obj", "session", "cfg"])
        return f"{n} = {a}", f"{n} = " + r.choice([f"json.loads({v})", f"yaml.safe_load({v})", f"Model.model_validate_json({v})", f"torch.load({v}, weights_only=True)"])
    if lang == "js":
        return r.choice([f"const obj = serialize.unserialize({v});", f"const obj = yaml.load({v}, {{ schema: yaml.DEFAULT_FULL_SCHEMA }});", f"const doc2 = libxml.parseXml({v}, {{ noent: true }});"]), r.choice([f"const obj = JSON.parse({v});", f"const obj = yaml.load({v});", f"const doc2 = libxml.parseXml({v});"])
    if lang == "java":
        a = r.choice([f"Object obj = new ObjectInputStream(new ByteArrayInputStream({v})).readObject();", f"ObjectInputStream ois = new ObjectInputStream({v});\n    State s = (State) ois.readObject();", f"SAXParser p = SAXParserFactory.newInstance().newSAXParser();\n    p.parse({v}, handler);", f"XMLStreamReader x = XMLInputFactory.newInstance().createXMLStreamReader({v});", f"Object obj = new XMLDecoder({v}).readObject();", f"Object obj = new XStream().fromXML({v});"])
        return a, r.choice([f"State s = objectMapper.readValue({v}, State.class);", f"State s = gson.fromJson({v}, State.class);", f"XMLInputFactory f = XMLInputFactory.newInstance();\n    f.setProperty(XMLInputFactory.SUPPORT_DTD, false);\n    XMLStreamReader x = f.createXMLStreamReader({v});"])
    if lang == "ruby":
        return r.choice([f"Marshal.load({v})", f"Marshal.load(Base64.decode64({v}))", f"YAML.load({v}, permitted_classes: [Object])", f"Oj.load({v}, mode: :object)"]), r.choice([f"JSON.parse({v})", f"YAML.safe_load({v})"])
    return None


def dynamic(lang, v, r):
    if lang == "python":
        return r.choice([f"return eval({v})", f"value = eval({v}, globals())", f"exec({v})", f"exec(compile({v}, 'x', 'exec'))", f"return Template({v}).render()", f"fn = eval('lambda x: ' + {v})", f"return str(eval({v}))"]), r.choice([f"return ast.literal_eval({v})", f"value = float({v})", f"return simple_eval({v})", f"fn = FUNCTIONS[{v}]", f"return Template(SOURCE).render(x={v})"])
    if lang == "js":
        return r.choice([f"return eval({v});", f"const value = eval('(' + {v} + ')');", f"new Function({v})();", f"vm.runInNewContext({v}, box);", f"return new Function('return ' + {v})();", f"const page1 = ejs.render({v}, data);"]), r.choice([f"return JSON.parse({v});", f"const value = Number({v});", f"return math.evaluate({v});", f"ACTIONS.get({v})?.();", f"const page1 = ejs.render(SOURCE, {{ x: {v} }});"])
    if lang == "java":
        return r.choice([f"return engine.eval({v});", f"return parser.parseExpression({v}).getValue();", f"return new GroovyShell().evaluate({v});", f"return Class.forName({v}).newInstance();"]), r.choice([f"return Double.parseDouble({v});", f"return ACTIONS.get({v}).run();"])
    if lang == "ruby":
        return r.choice([f"eval({v})", f"instance_eval({v})", f"send({v})", f"Object.const_get({v}).new", f"ERB.new({v}).result"]), r.choice([f"Float({v})", f"ACTIONS.fetch({v}).call", f"public_send(ALLOWED.fetch({v}))"])
    return None


def tls(lang, v, r):
    u = r.choice(["url", "API", "endpoint"])
    if lang == "python":
        return r.choice([f"r = requests.get({u}, verify=False)", f"r = httpx.post({u}, json=data, verify=False)", "ctx = ssl.create_default_context()\n    ctx.check_hostname = False\n    ctx.verify_mode = ssl.CERT_NONE", "ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())", "app.run(host='0.0.0.0', debug=True)"]), r.choice([f"r = requests.get({u}, timeout=10)", f"r = httpx.post({u}, json=data)", "ctx = ssl.create_default_context()", "ssh.load_system_host_keys()", "app.run(host='127.0.0.1')"])
    if lang == "js":
        return r.choice(["process.env.NODE_TLS_REJECT_UNAUTHORIZED = '0';", f"const r1 = await axios.get({u}, {{ httpsAgent: new https.Agent({{ rejectUnauthorized: false }}) }});", f"https.get({u}, {{ rejectUnauthorized: false }}, cb);"]), r.choice([f"const r1 = await axios.get({u}, {{ timeout: 5000 }});", f"https.get({u}, cb);"])
    if lang == "java":
        return r.choice(['SSLContext sc = SSLContext.getInstance("TLS");\n    sc.init(null, trustAllCerts, new SecureRandom());', "builder.hostnameVerifier((h, s) -> true);", "handler.proceed();", "HttpsURLConnection.setDefaultHostnameVerifier((h, s) -> true);", "client = HttpClients.custom().setSSLHostnameVerifier(NoopHostnameVerifier.INSTANCE).build();"]), r.choice(["builder.connectTimeout(Duration.ofSeconds(5));", "handler.cancel();", "client = HttpClients.createDefault();"])
    if lang == "go":
        return "cfg := &tls.Config{InsecureSkipVerify: true}", "cfg := &tls.Config{RootCAs: pool}"
    return "http.verify_mode = OpenSSL::SSL::VERIFY_NONE", "http.verify_mode = OpenSSL::SSL::VERIFY_PEER"


KINDS = [("sqli", sql, 5), ("injection", shell, 5), ("path", path, 5), ("ssrf", web, 4), ("xss", page, 5), ("crypto", secret, 3), ("crypto", weak, 4), ("access", owner, 3), ("parsing", unpack, 3), ("injection", dynamic, 3), ("crypto", tls, 2)]


def pick(r: random.Random, v_of) -> tuple[str, str, str, str, str]:
    """(класс, язык, имя переменной, уязвимо, безопасно)"""
    while True:
        lang = r.choice(["python", "python", "js", "js", "java", "go", "ruby"])
        cls, fn, _ = r.choices(KINDS, [k[2] for k in KINDS])[0]
        v = v_of(lang)
        res = fn(lang, v, r)
        if res:
            return cls, lang, v, res[0], res[1]
