"""Учебные примеры «уязвимо / безопасно» на типичных ошибках приложений.

В библиотеках с CVE такие простые ошибки редки, а в приложениях начинающих — часты. Имена переменных, порядок и окружение
случайные. Метрики на этих примерах НЕ показываем как качество модели: они нужны только для обучения.
"""

from __future__ import annotations

import random

import compose

W = "user item order note post file report task photo game score team school lesson book ticket message comment product invoice city event".split()
P = "id name q query title path file key value text page slug email code lang sort filter ref token url target next data body cmd host".split()
SECRETS = ["sk_live_%s", "ghp_%s", "AKIA%s", "admin%s", "P@ss%s", "secret-%s", "%s"]

# (класс, язык, уязвимо, безопасно). {t} таблица/сущность, {p} параметр, {v} переменная, {f} функция, {s} секрет
T: list[tuple[str, str, str, str]] = [
    ("sqli", "python", 'cur.execute("SELECT * FROM {t} WHERE {p} = \'" + {v} + "\'")', 'cur.execute("SELECT * FROM {t} WHERE {p} = ?", ({v},))'),
    ("sqli", "python", 'db.execute(f"SELECT * FROM {t} WHERE {p} = {{{v}}}")', 'db.execute("SELECT * FROM {t} WHERE {p} = %s", [{v}])'),
    ("sqli", "python", 'sql = "DELETE FROM {t} WHERE {p}=%s" % {v}\n    conn.execute(sql)', 'sql = "DELETE FROM {t} WHERE {p}=%s"\n    conn.execute(sql, ({v},))'),
    ("sqli", "python", 'rows = {t}.objects.raw("SELECT * FROM {t} WHERE {p} LIKE \'%{{}}%\'".format({v}))', 'rows = {t}.objects.filter({p}__icontains={v})'),
    ("injection", "python", 'os.system("convert " + {v} + " out.png")', 'subprocess.run(["convert", {v}, "out.png"], check=True)'),
    ("injection", "python", 'subprocess.check_output(f"ping -c 1 {{{v}}}", shell=True)', 'subprocess.check_output(["ping", "-c", "1", "--", {v}])'),
    ("injection", "python", "result = eval({v})", "result = ast.literal_eval({v})"),
    ("injection", "python", "exec({v})", "ACTIONS[{v}]()"),
    ("injection", "python", "return render_template_string({v})", 'return render_template("{t}.html", {p}={v})'),
    ("xss", "python", 'return "<h1>Hello " + {v} + "</h1>"', 'return "<h1>Hello " + escape({v}) + "</h1>"'),
    ("xss", "python", 'return HttpResponse(f"<p>{{{v}}}</p>")', 'return render(request, "{t}.html", {{"{p}": {v}}})'),
    ("xss", "python", "return mark_safe({v})", 'return format_html("<b>{{}}</b>", {v})'),
    ("path", "python", 'return open("uploads/" + {v}).read()', 'path = os.path.realpath(os.path.join(BASE, {v}))\n    if not path.startswith(BASE + os.sep):\n        abort(403)\n    return open(path).read()'),
    ("path", "python", 'return send_file(os.path.join("files", {v}))', 'return send_from_directory("files", {v})'),
    ("path", "python", 'up = request.files["{p}"]\n    up.save(os.path.join(UPLOADS, up.filename))', 'up = request.files["{p}"]\n    up.save(os.path.join(UPLOADS, secure_filename(up.filename)))'),
    ("path", "python", "tarfile.open({v}).extractall(dest)", 'tarfile.open({v}).extractall(dest, filter="data")'),
    ("ssrf", "python", "return requests.get({v}).text", 'if urlparse({v}).hostname not in ALLOWED_HOSTS:\n        abort(400)\n    return requests.get({v}, timeout=5, allow_redirects=False).text'),
    ("ssrf", "python", "return redirect({v})", 'return redirect(url_for("{t}"))'),
    ("parsing", "python", "obj = pickle.loads({v})", "obj = json.loads({v})"),
    ("parsing", "python", "cfg = yaml.load({v}, Loader=yaml.Loader)", "cfg = yaml.safe_load({v})"),
    ("parsing", "python", "tree = lxml.etree.fromstring({v})", "tree = defusedxml.ElementTree.fromstring({v})"),
    ("crypto", "python", "hashed = hashlib.md5({v}.encode()).hexdigest()\n    save_password(hashed)", "hashed = bcrypt.hashpw({v}.encode(), bcrypt.gensalt())\n    save_password(hashed)"),
    ("crypto", "python", 'token = "".join(random.choice(string.ascii_letters) for _ in range(16))', "token = secrets.token_urlsafe(32)"),
    ("crypto", "python", 'API_KEY = "{s}"\n    client = Client(API_KEY)', 'API_KEY = os.environ["API_KEY"]\n    client = Client(API_KEY)'),
    ("crypto", "python", "r = requests.post(API, json=payload, verify=False)", "r = requests.post(API, json=payload, timeout=10)"),
    ("crypto", "python", 'data = jwt.decode({v}, options={{"verify_signature": False}})', 'data = jwt.decode({v}, SECRET, algorithms=["HS256"])'),
    ("leak", "python", "except Exception:\n        return traceback.format_exc(), 500", 'except Exception:\n        app.logger.exception("{t} failed")\n        return "error", 500'),
    ("leak", "python", 'logging.info("login %s password %s", login, password)', 'logging.info("login %s", login)'),
    ("access", "python", '{t} = {t}s.get({v})\n    db.session.delete({t})\n    db.session.commit()', '{t} = {t}s.get({v})\n    if {t}.owner_id != current_user.id:\n        abort(403)\n    db.session.delete({t})\n    db.session.commit()'),
    ("dos", "python", 'return bool(re.match(r"^(a+)+$", {v}))', 'return len({v}) < 200 and bool(re.match(r"^a+$", {v}))'),
    ("sqli", "js", 'const rows = await db.query("SELECT * FROM {t} WHERE {p} = \'" + {v} + "\'");', 'const rows = await db.query("SELECT * FROM {t} WHERE {p} = ?", [{v}]);'),
    ("sqli", "js", "const rows = await pool.query(`SELECT * FROM {t} WHERE {p} = ${{{v}}}`);", 'const rows = await pool.query("SELECT * FROM {t} WHERE {p} = $1", [{v}]);'),
    ("sqli", "js", "const doc = await {t}.findOne({{ {p}: {v}, password: req.body.password }});", "const doc = await {t}.findOne({{ {p}: String({v}) }});\n  if (!doc || !(await bcrypt.compare(String(req.body.password), doc.hash))) return res.sendStatus(401);"),
    ("injection", "js", 'exec("convert " + {v} + " out.png", done);', 'execFile("convert", [{v}, "out.png"], done);'),
    ("injection", "js", "const out = execSync(`git log ${{{v}}}`);", 'const out = execFileSync("git", ["log", "--", {v}]);'),
    ("injection", "js", "const result = eval({v});", "const result = JSON.parse({v});"),
    ("injection", "js", 'const fn = new Function("x", {v});\n  return fn(1);', "const fn = handlers[{v}];\n  return fn ? fn(1) : null;"),
    ("xss", "js", 'document.getElementById("{t}").innerHTML = {v};', 'document.getElementById("{t}").textContent = {v};'),
    ("xss", "js", 'res.send("<h1>" + {v} + "</h1>");', 'res.send("<h1>" + escapeHtml({v}) + "</h1>");'),
    ("xss", "js", "el.insertAdjacentHTML(\"beforeend\", `<li>${{{v}}}</li>`);", 'const li = document.createElement("li");\n  li.textContent = {v};\n  el.append(li);'),
    ("xss", "js", "return <div dangerouslySetInnerHTML={{{{ __html: {v} }}}} />;", "return <div>{{{v}}}</div>;"),
    ("xss", "js", "$('#{t}').html({v});", "$('#{t}').text({v});"),
    ("path", "js", 'res.sendFile(path.join(__dirname, "files", {v}));', 'res.sendFile({v}, {{ root: path.join(__dirname, "files"), dotfiles: "deny" }});'),
    ("path", "js", 'const text = fs.readFileSync("./data/" + {v}, "utf8");', 'const full = path.resolve(BASE, {v});\n  if (!full.startsWith(BASE + path.sep)) return res.sendStatus(403);\n  const text = fs.readFileSync(full, "utf8");'),
    ("ssrf", "js", "const r = await fetch({v});\n  res.send(await r.text());", "const u = new URL({v});\n  if (!ALLOWED.has(u.hostname)) return res.sendStatus(400);\n  const r = await fetch(u, {{ redirect: 'error' }});\n  res.send(await r.text());"),
    ("ssrf", "js", "res.redirect({v});", 'res.redirect({v}.startsWith("/") && !{v}.startsWith("//") ? {v} : "/");'),
    ("proto", "js", "for (const k in src) {{\n    if (typeof src[k] === 'object') merge(dst[k], src[k]);\n    else dst[k] = src[k];\n  }}", "for (const k of Object.keys(src)) {{\n    if (k === '__proto__' || k === 'constructor' || k === 'prototype') continue;\n    if (typeof src[k] === 'object') merge(dst[k], src[k]);\n    else dst[k] = src[k];\n  }}"),
    ("proto", "js", "const {t} = await {t}s.create(req.body);", "const {{ {p}, title }} = req.body;\n  const {t} = await {t}s.create({{ {p}, title }});"),
    ("crypto", "js", 'const hash = crypto.createHash("md5").update({v}).digest("hex");\n  users.save({{ password: hash }});', "const hash = await bcrypt.hash({v}, 12);\n  users.save({{ password: hash }});"),
    ("crypto", "js", "const token = Math.random().toString(36).slice(2);", 'const token = crypto.randomBytes(32).toString("hex");'),
    ("crypto", "js", 'const apiKey = "{s}";\n  const client = new Client(apiKey);', "const apiKey = process.env.API_KEY;\n  const client = new Client(apiKey);"),
    ("crypto", "js", "const agent = new https.Agent({{ rejectUnauthorized: false }});", "const agent = new https.Agent({{ keepAlive: true }});"),
    ("crypto", "js", "const user = jwt.decode({v});\n  req.user = user;", "const user = jwt.verify({v}, SECRET, {{ algorithms: ['HS256'] }});\n  req.user = user;"),
    ("access", "js", "await {t}s.deleteOne({{ _id: {v} }});\n  res.sendStatus(204);", "const r = await {t}s.deleteOne({{ _id: {v}, owner: req.user.id }});\n  res.sendStatus(r.deletedCount ? 204 : 404);"),
    ("access", "js", "window.addEventListener('message', (e) => {{ handle(e.data); }});", "window.addEventListener('message', (e) => {{ if (e.origin !== ORIGIN) return; handle(e.data); }});"),
    ("leak", "js", "res.status(500).send(err.stack);", 'console.error(err);\n  res.status(500).send("error");'),
    ("leak", "js", 'console.log("login", login, "password", password);', 'console.log("login", login);'),
    ("dos", "js", "const ok = /^([a-z0-9]+[-.]?)+$/.test({v});", "const ok = {v}.length < 200 && /^[a-z0-9.-]+$/.test({v});"),
    ("dos", "js", "const re = new RegExp({v});\n  return list.filter((x) => re.test(x));", "return list.filter((x) => x.includes({v}));"),
    ("sqli", "java", 'ResultSet rs = conn.createStatement().executeQuery("SELECT * FROM {t} WHERE {p} = \'" + {v} + "\'");', 'PreparedStatement ps = conn.prepareStatement("SELECT * FROM {t} WHERE {p} = ?");\n    ps.setString(1, {v});\n    ResultSet rs = ps.executeQuery();'),
    ("sqli", "java", 'Cursor c = db.rawQuery("SELECT * FROM {t} WHERE {p} = \'" + {v} + "\'", null);', 'Cursor c = db.rawQuery("SELECT * FROM {t} WHERE {p} = ?", new String[] {{ {v} }});'),
    ("injection", "java", 'Process p = Runtime.getRuntime().exec("ping " + {v});', 'Process p = new ProcessBuilder("ping", "-c", "1", {v}).start();'),
    ("xss", "java", 'response.getWriter().write("<p>" + {v} + "</p>");', 'response.getWriter().write("<p>" + HtmlUtils.htmlEscape({v}) + "</p>");'),
    ("xss", "java", "webView.getSettings().setJavaScriptEnabled(true);\n    webView.loadUrl({v});", 'if (!"example.kz".equals(Uri.parse({v}).getHost())) return;\n    webView.loadUrl({v});'),
    ("path", "java", 'File f = new File("/data/uploads/" + {v});\n    return Files.readAllBytes(f.toPath());', 'Path f = BASE.resolve({v}).normalize();\n    if (!f.startsWith(BASE)) throw new SecurityException();\n    return Files.readAllBytes(f);'),
    ("ssrf", "java", "return new URL({v}).openStream().readAllBytes();", "URL u = new URL({v});\n    if (!ALLOWED.contains(u.getHost())) throw new SecurityException();\n    return u.openStream().readAllBytes();"),
    ("parsing", "java", "ObjectInputStream in = new ObjectInputStream({v});\n    return in.readObject();", "return mapper.readValue({v}, Dto.class);"),
    ("parsing", "java", "DocumentBuilder b = DocumentBuilderFactory.newInstance().newDocumentBuilder();\n    return b.parse({v});", 'DocumentBuilderFactory dbf = DocumentBuilderFactory.newInstance();\n    dbf.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);\n    return dbf.newDocumentBuilder().parse({v});'),
    ("crypto", "java", 'MessageDigest md = MessageDigest.getInstance("MD5");\n    return hex(md.digest({v}.getBytes()));', "return BCrypt.hashpw({v}, BCrypt.gensalt(12));"),
    ("crypto", "java", 'Cipher c = Cipher.getInstance("AES/ECB/PKCS5Padding");', 'Cipher c = Cipher.getInstance("AES/GCM/NoPadding");'),
    ("crypto", "java", "String token = String.valueOf(new Random().nextLong());", "byte[] b = new byte[32];\n    new SecureRandom().nextBytes(b);\n    String token = hex(b);"),
    ("crypto", "java", 'String password = "{s}";\n    return DriverManager.getConnection(URL, "root", password);', 'String password = System.getenv("DB_PASSWORD");\n    return DriverManager.getConnection(URL, "root", password);'),
    ("leak", "java", 'Log.d("Auth", "password=" + password);', 'Log.d("Auth", "login attempt");'),
    ("sqli", "go", 'rows, err := db.Query("SELECT * FROM {t} WHERE {p} = \'" + {v} + "\'")', 'rows, err := db.Query("SELECT * FROM {t} WHERE {p} = $1", {v})'),
    ("sqli", "go", 'q := fmt.Sprintf("SELECT * FROM {t} WHERE {p} = \'%s\'", {v})\n\trows, err := db.Query(q)', 'q := "SELECT * FROM {t} WHERE {p} = ?"\n\trows, err := db.Query(q, {v})'),
    ("injection", "go", 'out, err := exec.Command("sh", "-c", "ping -c 1 "+{v}).Output()', 'out, err := exec.Command("ping", "-c", "1", {v}).Output()'),
    ("xss", "go", 'fmt.Fprintf(w, "<h1>%s</h1>", {v})', 'fmt.Fprintf(w, "<h1>%s</h1>", html.EscapeString({v}))'),
    ("path", "go", 'data, err := os.ReadFile("uploads/" + {v})', 'data, err := os.ReadFile(filepath.Join("uploads", filepath.Base({v})))'),
    ("ssrf", "go", "resp, err := http.Get({v})", "u, err := url.Parse({v})\n\tif err != nil || !allowed[u.Hostname()] {{\n\t\treturn\n\t}}\n\tresp, err := client.Get(u.String())"),
    ("crypto", "go", "tr := &http.Transport{{TLSClientConfig: &tls.Config{{InsecureSkipVerify: true}}}}", "tr := &http.Transport{{TLSClientConfig: &tls.Config{{MinVersion: tls.VersionTLS12}}}}"),
    ("crypto", "go", "sum := md5.Sum([]byte({v}))\n\tuser.Password = hex.EncodeToString(sum[:])", "sum, err := bcrypt.GenerateFromPassword([]byte({v}), 12)\n\tuser.Password = string(sum)"),
    ("dos", "go", "body, err := io.ReadAll(r.Body)", "body, err := io.ReadAll(http.MaxBytesReader(w, r.Body, 1<<20))"),
    ("sqli", "ruby", '@{t}s = {T}.where("{p} = \'#{{{v}}}\'")', '@{t}s = {T}.where({p}: {v})'),
    ("injection", "ruby", "out = `ping -c 1 #{{{v}}}`", 'out, _ = Open3.capture2("ping", "-c", "1", {v})'),
    ("xss", "ruby", "render html: {v}.html_safe", "render plain: {v}"),
    ("path", "ruby", 'send_file Rails.root.join("files", {v})', 'send_file Rails.root.join("files", File.basename({v}))'),
    ("parsing", "ruby", "obj = Marshal.load({v})", "obj = JSON.parse({v})"),
    ("parsing", "ruby", "cfg = YAML.unsafe_load({v})", "cfg = YAML.safe_load({v})"),
    ("proto", "ruby", "{T}.create(params[:{t}])", "{T}.create(params.require(:{t}).permit(:{p}, :title))"),
    ("ssrf", "ruby", "redirect_to {v}", "redirect_to root_path"),
    # ── ещё варианты тех же ошибок ──
    ("sqli", "python", 'cursor.execute("INSERT INTO {t}s ({p}) VALUES (\'" + {v} + "\')")', 'cursor.execute("INSERT INTO {t}s ({p}) VALUES (%s)", ({v},))'),
    ("sqli", "python", 'q = "UPDATE {t} SET {p} = \'%s\' WHERE id = %s" % ({v}, pk)\n    engine.execute(q)', 'q = text("UPDATE {t} SET {p} = :{p} WHERE id = :id")\n    engine.execute(q, {{"{p}": {v}, "id": pk}})'),
    ("injection", "python", 'subprocess.call("tar czf backup.tgz " + {v}, shell=True)', 'subprocess.call(["tar", "czf", "backup.tgz", "--", {v}])'),
    ("injection", "python", 'subprocess.Popen(["bash", "-c", "grep " + {v} + " log.txt"])', 'subprocess.Popen(["grep", "--", {v}, "log.txt"])'),
    ("injection", "python", 'mod = __import__({v})\n    return mod.run()', 'mod = PLUGINS.get({v})\n    return mod.run() if mod else None'),
    ("path", "python", 'os.remove("static/" + {v})', 'os.remove(os.path.join("static", os.path.basename({v})))'),
    ("path", "python", "with zipfile.ZipFile({v}) as z:\n        for n in z.namelist():\n            open(os.path.join(dest, n), 'wb').write(z.read(n))", "with zipfile.ZipFile({v}) as z:\n        z.extractall(dest)"),
    ("path", "python", "p = Path(ROOT) / {v}\n    return p.read_text()", "p = (Path(ROOT) / {v}).resolve()\n    if not p.is_relative_to(ROOT):\n        raise PermissionError\n    return p.read_text()"),
    ("ssrf", "python", "img = urllib.request.urlopen({v}).read()", "if not is_public_host({v}):\n        raise ValueError\n    img = urllib.request.urlopen({v}, timeout=5).read()"),
    ("ssrf", "python", 'return HttpResponseRedirect(request.GET.get("next"))', 'nxt = request.GET.get("next")\n    if not url_has_allowed_host_and_scheme(nxt, request.get_host()):\n        nxt = "/"\n    return HttpResponseRedirect(nxt)'),
    ("ssrf", "python", "async with aiohttp.ClientSession() as s:\n        async with s.get({v}) as r:\n            return await r.text()", "check_allowed_host({v})\n    async with aiohttp.ClientSession() as s:\n        async with s.get({v}, allow_redirects=False) as r:\n            return await r.text()"),
    ("crypto", "python", "user.password = sha256({v}.encode()).hexdigest()\n    user.save()", "user.password = generate_password_hash({v})\n    user.save()"),
    ("crypto", "python", 'app.secret_key = "{s}"\n    app.run()', 'app.secret_key = os.environ["SECRET_KEY"]\n    app.run()'),
    ("crypto", "python", 'conn = psycopg2.connect(host="db", user="admin", password="{s}")', 'conn = psycopg2.connect(os.environ["DATABASE_URL"])'),
    ("crypto", "python", "ctx = ssl._create_unverified_context()", "ctx = ssl.create_default_context()"),
    ("crypto", "python", "cipher = AES.new(key, AES.MODE_ECB)", "cipher = AES.new(key, AES.MODE_GCM)"),
    ("access", "python", "return jsonify([u.to_dict() for u in User.query.all()])", "if not current_user.is_admin:\n        abort(403)\n    return jsonify([u.to_dict() for u in User.query.all()])"),
    ("dos", "python", 'n = int({v})\n    return "x" * n', 'n = min(int({v}), 1000)\n    return "x" * n'),
    ("leak", "python", "except Exception as e:\n        return jsonify(error=str(e)), 500", 'except Exception:\n        log.exception("fail")\n        return jsonify(error="internal error"), 500'),
    ("sqli", "js", "db.run(`INSERT INTO {t}s ({p}) VALUES ('${{{v}}}')`);", "db.run('INSERT INTO {t}s ({p}) VALUES (?)', [{v}]);"),
    ("sqli", "js", "const list = await prisma.$queryRawUnsafe(`SELECT * FROM {t} WHERE {p} = '${{{v}}}'`);", "const list = await prisma.{t}.findMany({{ where: {{ {p}: {v} }} }});"),
    ("sqli", "js", "const items2 = await sequelize.query('SELECT * FROM {t} WHERE {p} = ' + {v});", "const items2 = await sequelize.query('SELECT * FROM {t} WHERE {p} = :{p}', {{ replacements: {{ {p}: {v} }} }});"),
    ("injection", "js", "spawn('sh', ['-c', 'zip -r out.zip ' + {v}]);", "spawn('zip', ['-r', 'out.zip', '--', {v}]);"),
    ("injection", "js", "setTimeout({v}, 100);\n  vm.runInThisContext({v});", "setTimeout(() => refresh(), 100);"),
    ("xss", "js", "document.write('<p>' + {v} + '</p>');", "document.body.append(document.createTextNode({v}));"),
    ("xss", "js", "box.innerHTML = items.map((x) => `<li>${{x.{p}}}</li>`).join('');", "box.innerHTML = items.map((x) => `<li>${{escapeHtml(x.{p})}}</li>`).join('');"),
    ("xss", "js", "return res.end(`<html><body>${{{v}}}</body></html>`);", "return res.render('{t}', {{ {p}: {v} }});"),
    ("path", "js", "fs.unlink('uploads/' + {v}, done);", "fs.unlink(path.join('uploads', path.basename({v})), done);"),
    ("path", "js", "const out = path.join(dest, entry.fileName);\n  stream.pipe(fs.createWriteStream(out));", "const out = path.resolve(dest, entry.fileName);\n  if (!out.startsWith(dest + path.sep)) throw new Error('bad entry');\n  stream.pipe(fs.createWriteStream(out));"),
    ("path", "js", "const up = multer({{ storage: multer.diskStorage({{ filename: (rq, f, cb) => cb(null, f.originalname) }}) }});", "const up = multer({{ storage: multer.diskStorage({{ filename: (rq, f, cb) => cb(null, crypto.randomUUID()) }}), limits: {{ fileSize: 1e6 }} }});"),
    ("ssrf", "js", "const page = await got({v});\n  res.send(page.body);", "if (!isAllowedUrl({v})) return res.sendStatus(400);\n  const page = await got({v}, {{ followRedirect: false }});\n  res.send(page.body);"),
    ("ssrf", "js", "window.location.href = {v};", "window.location.href = '/{t}/' + encodeURIComponent({v});"),
    ("crypto", "js", "mongoose.connect('mongodb://admin:{s}@db.example.com/{t}');", "mongoose.connect(process.env.MONGO_URL);"),
    ("crypto", "js", "app.use(session({{ secret: '{s}', resave: false }}));", "app.use(session({{ secret: process.env.SESSION_SECRET, resave: false, cookie: {{ secure: true, httpOnly: true }} }}));"),
    ("crypto", "js", "const otp = Math.floor(Math.random() * 900000 + 100000);\n  await sendSms(phone, otp);", "const otp = crypto.randomInt(100000, 1000000);\n  await sendSms(phone, otp);"),
    ("crypto", "js", "const c = crypto.createCipheriv('des-ecb', key, null);", "const c = crypto.createCipheriv('aes-256-gcm', key, crypto.randomBytes(12));"),
    ("access", "js", "app.get('/admin/{t}s', async (rq, rs) => rs.json(await {t}s.find()));", "app.get('/admin/{t}s', requireAdmin, async (rq, rs) => rs.json(await {t}s.find()));"),
    ("access", "js", "app.use(cors({{ origin: true, credentials: true }}));", "app.use(cors({{ origin: 'https://example.kz', credentials: true }}));"),
    ("leak", "js", "res.json(await User.findById({v}));", "res.json(await User.findById({v}).select('name avatar'));"),
    ("proto", "js", "Object.assign(user, req.body);\n  await user.save();", "user.name = req.body.name;\n  await user.save();"),
    ("proto", "js", "const keys = {v}.split('.');\n  let o = obj;\n  while (keys.length > 1) o = o[keys.shift()] ??= {{}};\n  o[keys[0]] = value;", "const keys = {v}.split('.');\n  if (keys.some((k) => k === '__proto__' || k === 'constructor' || k === 'prototype')) return;\n  let o = obj;\n  while (keys.length > 1) o = o[keys.shift()] ??= {{}};\n  o[keys[0]] = value;"),
    ("sqli", "java", 'stmt.executeUpdate("DELETE FROM {t} WHERE {p} = " + {v});', 'PreparedStatement st = conn.prepareStatement("DELETE FROM {t} WHERE {p} = ?");\n    st.setString(1, {v});\n    st.executeUpdate();'),
    ("sqli", "java", 'Query q = em.createQuery("from {T} where {p} = \'" + {v} + "\'");', 'Query q = em.createQuery("from {T} where {p} = :{p}").setParameter("{p}", {v});'),
    ("injection", "java", 'Object r = new ScriptEngineManager().getEngineByName("js").eval({v});', "Object r = Calculator.evaluate({v});"),
    ("injection", "java", 'new ProcessBuilder("sh", "-c", "ls " + {v}).start();', 'new ProcessBuilder("ls", "--", {v}).start();'),
    ("path", "java", 'file.transferTo(new File(UPLOAD_DIR + file.getOriginalFilename()));', 'file.transferTo(new File(UPLOAD_DIR, UUID.randomUUID() + ".bin"));'),
    ("ssrf", "java", "response.sendRedirect({v});", 'response.sendRedirect("/{t}");'),
    ("crypto", "java", "conn.setHostnameVerifier((host, session) -> true);", "conn.setConnectTimeout(5000);"),
    ("crypto", "java", "public void checkServerTrusted(X509Certificate[] chain, String type) {{ }}", "public void checkServerTrusted(X509Certificate[] chain, String type) throws CertificateException {{ base.checkServerTrusted(chain, type); }}"),
    ("crypto", "java", 'SharedPreferences.Editor e = prefs.edit();\n    e.putString("password", password).apply();', 'SharedPreferences.Editor e = encryptedPrefs.edit();\n    e.putString("token", token).apply();'),
    ("access", "java", "http.csrf().disable().authorizeRequests().anyRequest().permitAll();", 'http.authorizeRequests().antMatchers("/public/**").permitAll().anyRequest().authenticated();'),
    ("parsing", "java", "return new Yaml().load({v});", "return new Yaml(new SafeConstructor(new LoaderOptions())).load({v});"),
    ("leak", "java", "e.printStackTrace(response.getWriter());", 'log.error("failed", e);\n    response.sendError(500);'),
    ("injection", "go", 'cmd := exec.Command("/bin/sh", "-c", fmt.Sprintf("zip out.zip %s", {v}))\n\tcmd.Run()', 'cmd := exec.Command("zip", "out.zip", "--", {v})\n\tcmd.Run()'),
    ("xss", "go", 'tmpl.Execute(w, template.HTML({v}))', "tmpl.Execute(w, {v})"),
    ("path", "go", "f, err := os.Create(filepath.Join(dst, hdr.Name))\n\tio.Copy(f, tr)", 'if strings.Contains(hdr.Name, "..") {{\n\t\treturn\n\t}}\n\tf, err := os.Create(filepath.Join(dst, filepath.Clean(hdr.Name)))\n\tio.Copy(f, tr)'),
    ("ssrf", "go", "http.Redirect(w, r, {v}, http.StatusFound)", 'http.Redirect(w, r, "/{t}", http.StatusFound)'),
    ("crypto", "go", 'token := fmt.Sprint(rand.Int63())', "b := make([]byte, 32)\n\tcrand.Read(b)\n\ttoken := hex.EncodeToString(b)"),
    ("crypto", "go", 'const apiKey = "{s}"\n\tclient := New(apiKey)', 'apiKey := os.Getenv("API_KEY")\n\tclient := New(apiKey)'),
    ("leak", "go", "http.Error(w, err.Error(), 500)", 'log.Println(err)\n\thttp.Error(w, "internal error", 500)'),
    ("access", "go", 'w.Header().Set("Access-Control-Allow-Origin", r.Header.Get("Origin"))\n\tw.Header().Set("Access-Control-Allow-Credentials", "true")', 'if allowedOrigins[r.Header.Get("Origin")] {{\n\t\tw.Header().Set("Access-Control-Allow-Origin", r.Header.Get("Origin"))\n\t}}'),
    ("injection", "ruby", 'system("convert #{{{v}}} out.png")', 'system("convert", {v}, "out.png")'),
    ("injection", "ruby", "result = eval({v})", "result = Integer({v})"),
    ("injection", "ruby", "obj = {v}.constantize.new", "obj = TYPES.fetch({v}).new"),
    ("sqli", "ruby", 'ActiveRecord::Base.connection.execute("DELETE FROM {t}s WHERE {p} = \'#{{{v}}}\'")', "{T}.where({p}: {v}).delete_all"),
    ("ssrf", "ruby", "body = URI.open({v}).read", "raise ArgumentError unless ALLOWED.include?(URI({v}).host)\n    body = Net::HTTP.get(URI({v}))"),
    ("access", "ruby", "{T}.find(params[:id]).destroy", "current_user.{t}s.find(params[:id]).destroy"),
    ("crypto", "ruby", "self.password = Digest::MD5.hexdigest({v})", "self.password = BCrypt::Password.create({v})"),
]
# Безобидный код, похожий на опасный: шаблонные строки, разметка из констант, запросы без данных пользователя
OK: list[tuple[str, str]] = [
    ("js", "const path1 = `M${{x}},${{y}} L${{x + w}},${{y + h}} Z`;"),
    ("js", 'out += `<path d="M${{x}},${{y}} Q${{x + 4}},${{y - h}} ${{x + 9}},${{y}}Z" fill="${{COLORS[i]}}"/>`;'),
    ("js", 'const svg = `<svg viewBox="0 0 ${{w}} ${{h}}"><circle cx="${{cx}}" cy="${{cy}}" r="${{r}}"/></svg>`;'),
    ("js", "el.style.transform = `translate(${{dx}}px, ${{dy}}px) scale(${{k}})`;"),
    ("js", "ctx.fillStyle = `rgba(${{r}}, ${{g}}, ${{b}}, ${{a}})`;\n  ctx.fillRect(x, y, w, h);"),
    ("js", "const key = `${{row}}:${{col}}`;\n  if (seen.has(key)) return;\n  seen.add(key);"),
    ("js", "console.log(`loaded ${{items.length}} {t}s in ${{ms}} ms`);"),
    ("js", "score.textContent = `${{points}} / ${{total}}`;"),
    ("js", "for (let i = 0; i < n; i++) {{\n    pos[i * 3] = Math.cos(a) * r;\n    pos[i * 3 + 1] = y + Math.random() * 0.2;\n  }}"),
    ("js", "enemy.x += Math.cos(dir) * speed * dt;\n  if (Math.random() < 0.3) enemy.attack(player);"),
    ("js", "panel.innerHTML = '';"),
    ("js", "const rows = await db.query('SELECT * FROM {t} ORDER BY id LIMIT 20');"),
    ("js", "const res2 = await fetch('/api/{t}s');\n  setItems(await res2.json());"),
    ("js", "const opts = {{ ...DEFAULTS, size: 4 }};\n  return Object.assign({{}}, DEFAULTS, opts);"),
    ("js", "return <li key={{x.id}} className={{`row ${{x.on ? 'on' : ''}}`}}>{{x.{p}}}</li>;"),
    ("js", "arr.sort((p, q) => p.t - q.t);\n  return arr[Math.floor(Math.random() * arr.length)];"),
    ("js", "const save = JSON.parse(localStorage.getItem('{t}') ?? '{{}}');"),
    ("python", 'print(f"{t}: {{count}} of {{total}}")'),
    ("python", 'label = f"{{first}} {{last}} ({{year}})"'),
    ("python", 'rows = conn.execute("SELECT * FROM {t} ORDER BY id").fetchall()'),
    ("python", "x = random.randint(0, 10)\n    y = random.choice(COLORS)\n    draw(x, y)"),
    ("python", 'with open("config.json") as fh:\n        cfg = json.load(fh)'),
    ("python", 'subprocess.run(["git", "status"], check=True)'),
    ("python", 'r = requests.get("https://api.example.com/{t}s", timeout=10)\n    return r.json()'),
    ("python", "best = max(items, key=lambda x: x.score)\n    return [x for x in items if x.score == best.score]"),
    ("java", 'String label = "{t} " + index + "/" + total;\n    view.setText(label);'),
    ("java", 'Cursor c = db.rawQuery("SELECT * FROM {t} ORDER BY id", null);'),
    ("java", "canvas.drawCircle(x, y, radius, paint);\n    invalidate();"),
    ("java", 'Log.d(TAG, "count=" + items.size());'),
    ("go", 'msg := fmt.Sprintf("%d {t}s in %s", n, time.Since(start))\n\tlog.Println(msg)'),
    ("go", 'rows, err := db.Query("SELECT * FROM {t} ORDER BY id LIMIT 20")'),
    ("go", 'data, err := os.ReadFile("config.json")'),
    ("ruby", 'puts "#{{count}} {t}s"'),
    ("ruby", "@{t}s = {T}.order(:created_at).limit(20)"),
]
SRC = {
    "python": ['{v} = request.args.get("{p}")', '{v} = request.form["{p}"]', '{v} = request.GET["{p}"]', '{v} = request.json["{p}"]', '{v} = input("{p}: ")', "{v} = self.{p}"],
    "js": ["const {v} = req.query.{p};", "const {v} = req.params.{p};", "const {v} = req.body.{p};", "const {v} = new URLSearchParams(location.search).get('{p}');", "const {{ {p}: {v} }} = props;"],
    "java": ['String {v} = request.getParameter("{p}");', 'String {v} = getIntent().getStringExtra("{p}");', "String {v} = input.getText().toString();"],
    "go": ['{v} := r.URL.Query().Get("{p}")', '{v} := r.FormValue("{p}")', '{v} := mux.Vars(r)["{p}"]'],
    "ruby": ["{v} = params[:{p}]", "{v} = params.fetch(:{p})"],
}
FILL = {
    "python": ["now = datetime.now()", "count += 1", "items = []", "if not {v}:\n        return None", 'logger.debug("start")', "total = sum(x.price for x in cart)", "session.commit()"],
    "js": ["const now = Date.now();", "count += 1;", "const items = [];", "if (!{v}) return null;", "setLoading(false);", "const total = cart.reduce((a, x) => a + x.price, 0);", "await next();"],
    "java": ["long now = System.currentTimeMillis();", "count++;", "List<String> items = new ArrayList<>();", "if ({v} == null) return null;", "progress.setVisibility(View.GONE);"],
    "go": ["now := time.Now()", "count++", 'if {v} == "" {{\n\t\treturn\n\t}}', "items := []string{{}}", "defer mu.Unlock()"],
    "ruby": ["now = Time.now", "count += 1", "return if {v}.nil?", "items = []"],
}
WRAP = {
    "python": ('@app.route("/{t}")\ndef {f}():\n    ', "\n    ", ""),
    "js": ("async function {f}(req, res) {{\n  ", "\n  ", "\n}}"),
    "java": ("  public Object {f}(HttpServletRequest request, HttpServletResponse response) throws Exception {{\n    ", "\n    ", "\n  }}"),
    "go": ("func {f}(w http.ResponseWriter, r *http.Request) {{\n\t", "\n\t", "\n}}"),
    "ruby": ("  def {f}\n    ", "\n    ", "\n  end"),
}
WRAP2 = {
    "python": ("def {f}(self, {v}):\n    ", "\n    ", ""),
    "js": ("router.get('/{t}/:{p}', (req, res) => {{\n  ", "\n  ", "\n}});"),
    "java": ("  private void {f}(String {v}) throws IOException {{\n    ", "\n    ", "\n  }}"),
    "go": ("func (s *Server) {f}(w http.ResponseWriter, r *http.Request) {{\n\t", "\n\t", "\n}}"),
    "ruby": ("  def self.{f}({v})\n    ", "\n    ", "\n  end"),
}


def make(n: int, seed: int = 7) -> list[dict]:
    r = random.Random(seed)
    out = []
    for i in range(n):
        cls, lang, bad, good = r.choice(T)
        t, p = r.choice(W), r.choice(P)
        v = r.choice([p, "raw", "val", "param", p + "Value" if lang in ("js", "java", "go") else p + "_value", t[0] + p])
        verb = r.choice(["get", "show", "load", "find", "save", "delete", "run", "handle", "export"])
        f = verb + "_" + t if lang in ("python", "ruby") else (verb.title() if lang == "go" else verb) + t.title()
        s = r.choice(SECRETS) % "".join(r.choices("abcdefXYZ0123456789", k=r.randint(4, 24)))
        d = dict(t=t, T=t.title(), p=p, v=v, f=f, s=s)
        a, sep, z = r.choice([WRAP, WRAP2])[lang]
        pre = [r.choice(SRC[lang])] if r.random() < 0.8 else []
        pre += r.sample(FILL[lang], r.randint(0, 2))
        r.shuffle(pre)
        post = r.sample(FILL[lang], r.randint(0, 2))
        build = lambda x: (a + sep.join(pre + [x] + post) + z).format(**d)  # noqa: E731
        base = {"eco": "synth", "pkg": f"synth{i}", "cls": cls, "lang": lang, "path": "", "name": f, "n": 1, "hint": True}
        out.append(base | {"kind": "pair", "old": build(bad), "new": build(good)})
        if i % 2 == 0:  # безобидные функции из двух-трёх кусочков
            lang, one = r.choice(OK)
            a, sep, z = r.choice([WRAP, WRAP2])[lang]
            body = [one] + [x for g, x in r.sample(OK, 6) if g == lang][:2] + r.sample(FILL[lang], r.randint(0, 2))
            r.shuffle(body)
            code = (a + sep.join(body) + z).format(**d)
            out.append(base | {"kind": "other", "lang": lang, "old": code})
    return out



BASE = {"python": "    ", "js": "  ", "java": "    ", "go": "\t", "ruby": "    "}
_END = {"python": (":", ")"), "js": (";", "{", "}"), "java": (";", "{", "}"), "go": ("{", "}", ")"), "ruby": ("do", ")", "end")}


def implant(host: str, lang: str, bad: str, good: str, r: random.Random) -> tuple[str, str] | None:
    """Вставляет кусочек в случайное место настоящей функции: так модель видит ошибку в живом окружении."""
    lines = host.split("\n")
    spots, depth = [], 0
    for i, x in enumerate(lines[:-1]):
        depth += x.count("(") - x.count(")") + x.count("[") - x.count("]")
        nxt = lines[i + 1]
        if depth == 0 and x.rstrip().endswith(_END[lang]) and nxt.strip() and nxt.strip()[0] not in "})].":
            spots.append((i + 1, nxt[: len(nxt) - len(nxt.lstrip())]))
    if not spots:
        return None
    at, ind = r.choice(spots)
    b = BASE[lang]

    def put(x: str) -> str:
        part = [ind + (y[len(b):] if k and y.startswith(b) else y) for k, y in enumerate(x.split("\n"))]
        return "\n".join(lines[:at] + part + lines[at:])

    return put(bad), put(good)


def implanted(hosts: list[dict], n: int, seed: int = 9) -> list[dict]:
    """hosts — обычные функции обучающей части ({"lang", "old"}). Шаблоны и составные ошибки поровну; часть — отдельными функциями."""
    r = random.Random(seed)
    by = {l: [h["old"] for h in hosts if h["lang"] == l and 4 <= h["old"].count("\n") <= 45] for l in BASE}
    names = P + ["raw", "val", "param", "answer", "user_input", "choice", "folder", "command", "address", "term", "number", "who", "what", "obj"]
    out = []

    def var(lang: str) -> str:
        v = r.choice(names)
        x = r.random()
        if x < 0.25:
            src = {"python": ["request.args['%s']", "request.form.get('%s')", "self.%s", "data['%s']", "event.%s", "args.%s"], "js": ["req.query.%s", "req.body.%s", "req.params.%s", "msg.%s", "this.%s", "props.%s", "data.%s"],
                   "java": ["req.getParameter(\"%s\")", "dto.get%s()", "this.%s"], "go": ["r.FormValue(\"%s\")", "in.%s", "c.Query(\"%s\")"], "ruby": ["params[:%s]", "@%s"]}[lang]
            return r.choice(src) % v
        return v if x < 0.7 else (r.choice(["user", "new", "input", "page"]) + v.title().replace("_", "") if lang in ("js", "java", "go") else r.choice(["user", "new", "input", "page"]) + "_" + v)

    while len(out) < n:
        if r.random() < 0.35:
            cls, lang, bad, good = r.choice(T)
            p = r.choice(P)
            v = r.choice([p, "raw", "val", "param", p + "_value"])
            t = r.choice(W)
            d = dict(t=t, T=t.title(), p=p, v=v, f="run", s=r.choice(SECRETS) % "".join(r.choices("abcdefXYZ0123456789", k=r.randint(4, 24))))
            bad, good = bad.format(**d), good.format(**d)
        else:
            cls, lang, v, bad, good = compose.pick(r, var)
            p = v if v.isidentifier() else "x"
        b = BASE[lang]
        src = ""
        if v.isidentifier() and r.random() < 0.5:
            src = r.choice(SRC[lang]).format(p=p, v=v) + "\n" + b
        if r.random() < 0.55:
            pair = implant(r.choice(by[lang]), lang, src + bad, src + good, r)
        else:  # короткая самостоятельная функция
            t = r.choice(W)
            f = r.choice(["get", "show", "load", "find", "save", "on", "run", "handle", "make", "check"]) + ("_" + t if lang in ("python", "ruby") else t.title())
            d = dict(t=t, p=p, v=p, f=f)
            a, sep, z = r.choice([WRAP, WRAP2])[lang]
            some = [x.format(**d) for x in r.sample(FILL[lang], r.randint(0, 2))]
            k = r.randint(0, len(some))
            pair = tuple(a.format(**d) + sep.join(some[:k] + [src + x] + some[k:]) + z.format(**d) for x in (bad, good))
        if pair:
            out.append({"eco": "synth", "pkg": "implant", "cls": cls, "lang": lang, "path": "", "name": "run", "n": 1, "hint": True, "kind": "pair", "old": pair[0], "new": pair[1]})
    return out

if __name__ == "__main__":
    for x in make(9000):  # все шаблоны должны собираться и делиться на функции
        assert x["old"].strip()
    for x in [x for x in make(12, 3) if x["kind"] == "pair"][:6]:
        print(x["cls"], x["lang"], "\n" + x["old"], "\n---\n" + x["new"], "\n")
