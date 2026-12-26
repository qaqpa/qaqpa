"""Пары «уязвимо / безопасно» для настройки: по ним подбирались шаблоны и пороги, поэтому результат на них завышен."""

CASES: list[tuple[str, str, str, str]] = [
    ("sqli", "python", '''
def find_pupil(conn, surname, klass):
    c = conn.cursor()
    c.execute("select id, surname, grade from pupils where surname like '%" + surname + "%' and class = " + klass + " order by surname")
    return [dict(r) for r in c.fetchall()]
''', '''
def find_pupil(conn, surname, klass):
    c = conn.cursor()
    c.execute("select id, surname, grade from pupils where surname like ? and class = ? order by surname", (f"%{surname}%", klass))
    return [dict(r) for r in c.fetchall()]
'''),
    ("injection", "python", '''
@bot.message_handler(commands=["weather"])
def weather(message):
    city = message.text.split(maxsplit=1)[1]
    answer = os.popen("curl -s wttr.in/" + city + "?format=3").read()
    bot.reply_to(message, answer)
''', '''
@bot.message_handler(commands=["weather"])
def weather(message):
    city = message.text.split(maxsplit=1)[1]
    answer = requests.get("https://wttr.in/" + quote(city), params={"format": 3}, timeout=10).text
    bot.reply_to(message, answer)
'''),
    ("injection", "python", '''
def calc(update, context):
    expr = " ".join(context.args)
    try:
        update.message.reply_text(str(eval(expr)))
    except Exception:
        update.message.reply_text("?")
''', '''
def calc(update, context):
    expr = " ".join(context.args)
    try:
        update.message.reply_text(str(safe_arith(ast.parse(expr, mode="eval").body)))
    except Exception:
        update.message.reply_text("?")
'''),
    ("path", "python", '''
class Download(View):
    def get(self, request):
        fname = request.GET.get("f")
        with open(settings.MEDIA_ROOT + "/" + fname, "rb") as fh:
            return HttpResponse(fh.read(), content_type="application/octet-stream")
''', '''
class Download(View):
    def get(self, request, pk):
        doc = get_object_or_404(Document, pk=pk, owner=request.user)
        with doc.file.open("rb") as fh:
            return HttpResponse(fh.read(), content_type="application/octet-stream")
'''),
    ("parsing", "python", '''
def load_session(cookie):
    raw = base64.b64decode(cookie)
    session = pickle.loads(raw)
    return session.get("user")
''', '''
def load_session(cookie):
    raw = signer.unsign(cookie, max_age=3600)
    session = json.loads(raw)
    return session.get("user")
'''),
    ("ssrf", "python", '''
@router.post("/import-avatar")
async def import_avatar(payload: dict, user=Depends(current_user)):
    async with httpx.AsyncClient() as client:
        r = await client.get(payload["image_url"], follow_redirects=True)
    storage.put(user.id, r.content)
    return {"ok": True}
''', '''
@router.post("/import-avatar")
async def import_avatar(image: UploadFile, user=Depends(current_user)):
    data = await image.read(MAX_AVATAR)
    storage.put(user.id, data)
    return {"ok": True}
'''),
    ("crypto", "python", '''
def register(login, password):
    digest = hashlib.sha1(password.encode("utf-8")).hexdigest()
    users.insert_one({"login": login, "password": digest})
''', '''
def register(login, password):
    digest = argon2.PasswordHasher().hash(password)
    users.insert_one({"login": login, "password": digest})
'''),
    ("crypto", "python", '''
def reset_code(user):
    code = str(random.randint(1000, 9999))
    cache.set("reset:" + user.email, code)
    send_mail(user.email, "Code: " + code)
''', '''
def reset_code(user):
    code = secrets.token_urlsafe(24)
    cache.set("reset:" + user.email, code, 900)
    send_mail(user.email, "Code: " + code)
'''),
    ("sqli", "js", '''
app.post('/login', (req, res) => {
  const { login, pass } = req.body;
  connection.query("SELECT id FROM accounts WHERE login='" + login + "' AND pass='" + pass + "'", (err, rows) => {
    if (rows.length) { req.session.uid = rows[0].id; res.redirect('/home'); }
    else res.status(401).end();
  });
});
''', '''
app.post('/login', (req, res) => {
  const { login, pass } = req.body;
  connection.query('SELECT id, hash FROM accounts WHERE login=?', [login], async (err, rows) => {
    if (rows.length && await argon2.verify(rows[0].hash, pass)) { req.session.uid = rows[0].id; res.redirect('/home'); }
    else res.status(401).end();
  });
});
'''),
    ("xss", "js", '''
function renderChat(messages) {
  const box = document.querySelector('.chat');
  box.innerHTML = '';
  for (const m of messages) {
    box.innerHTML += '<div class="msg"><b>' + m.author + '</b>: ' + m.text + '</div>';
  }
}
''', '''
function renderChat(messages) {
  const box = document.querySelector('.chat');
  box.replaceChildren(...messages.map((m) => {
    const row = document.createElement('div');
    row.className = 'msg';
    row.textContent = m.author + ': ' + m.text;
    return row;
  }));
}
'''),
    ("xss", "js", '''
export function Article({ post }) {
  return (
    <article>
      <h2>{post.title}</h2>
      <section dangerouslySetInnerHTML={{ __html: marked(post.body) }} />
    </article>
  );
}
''', '''
export function Article({ post }) {
  return (
    <article>
      <h2>{post.title}</h2>
      <section dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(marked(post.body)) }} />
    </article>
  );
}
'''),
    ("injection", "js", '''
client.on('messageCreate', async (msg) => {
  if (!msg.content.startsWith('!yt ')) return;
  const link = msg.content.slice(4);
  child_process.exec('yt-dlp -x ' + link + ' -o track.mp3', () => msg.reply('готово'));
});
''', '''
client.on('messageCreate', async (msg) => {
  if (!msg.content.startsWith('!yt ')) return;
  const link = new URL(msg.content.slice(4));
  child_process.spawn('yt-dlp', ['-x', '-o', 'track.mp3', '--', link.href]).on('close', () => msg.reply('готово'));
});
'''),
    ("path", "js", '''
http.createServer((req, res) => {
  const file = './public' + decodeURIComponent(req.url);
  fs.readFile(file, (err, buf) => {
    if (err) { res.writeHead(404); return res.end(); }
    res.end(buf);
  });
}).listen(8080);
''', '''
http.createServer((req, res) => {
  const file = path.resolve('./public', '.' + path.posix.normalize(decodeURIComponent(req.url)));
  if (!file.startsWith(path.resolve('./public') + path.sep)) { res.writeHead(403); return res.end(); }
  fs.readFile(file, (err, buf) => {
    if (err) { res.writeHead(404); return res.end(); }
    res.end(buf);
  });
}).listen(8080);
'''),
    ("proto", "js", '''
function deepExtend(target, source) {
  Object.keys(source).forEach((key) => {
    if (source[key] && typeof source[key] === 'object') {
      target[key] = deepExtend(target[key] || {}, source[key]);
    } else {
      target[key] = source[key];
    }
  });
  return target;
}
''', '''
function deepExtend(target, source) {
  Object.keys(source).forEach((key) => {
    if (key === '__proto__' || key === 'constructor' || key === 'prototype') return;
    if (source[key] && typeof source[key] === 'object') {
      target[key] = deepExtend(Object.hasOwn(target, key) ? target[key] : {}, source[key]);
    } else {
      target[key] = source[key];
    }
  });
  return target;
}
'''),
    ("access", "js", '''
router.put('/users/:id', async (req, res) => {
  const user = await User.findByPk(req.params.id);
  user.email = req.body.email;
  user.role = req.body.role;
  await user.save();
  res.json(user);
});
''', '''
router.put('/users/me', requireLogin, async (req, res) => {
  const user = await User.findByPk(req.user.id);
  user.email = validateEmail(req.body.email);
  await user.save();
  res.json({ id: user.id, email: user.email });
});
'''),
    ("crypto", "js", '''
const firebase = initializeApp({ projectId: 'school-app' });
const JWT_SECRET = 'supersecret123';
export function issue(user) {
  return jwt.sign({ id: user.id, admin: user.admin }, JWT_SECRET);
}
''', '''
const firebase = initializeApp({ projectId: 'school-app' });
const JWT_SECRET = process.env.JWT_SECRET;
export function issue(user) {
  return jwt.sign({ id: user.id }, JWT_SECRET, { expiresIn: '1h', algorithm: 'HS256' });
}
'''),
    ("ssrf", "js", '''
app.get('/proxy', async (req, res) => {
  const upstream = await axios.get(req.query.u, { responseType: 'stream' });
  upstream.data.pipe(res);
});
''', '''
app.get('/proxy/:kind', async (req, res) => {
  const base = UPSTREAMS[req.params.kind];
  if (!base) return res.sendStatus(404);
  const upstream = await axios.get(base, { responseType: 'stream', maxRedirects: 0 });
  upstream.data.pipe(res);
});
'''),
    ("sqli", "java", '''
public List<Note> search(String term) {
    SQLiteDatabase db = helper.getReadableDatabase();
    Cursor cur = db.rawQuery("SELECT * FROM notes WHERE title LIKE '%" + term + "%'", null);
    return NoteMapper.all(cur);
}
''', '''
public List<Note> search(String term) {
    SQLiteDatabase db = helper.getReadableDatabase();
    Cursor cur = db.query("notes", null, "title LIKE ?", new String[]{"%" + term + "%"}, null, null, "title");
    return NoteMapper.all(cur);
}
'''),
    ("path", "java", '''
public void unzip(InputStream src, File outDir) throws IOException {
    ZipInputStream zis = new ZipInputStream(src);
    ZipEntry entry;
    while ((entry = zis.getNextEntry()) != null) {
        File target = new File(outDir, entry.getName());
        target.getParentFile().mkdirs();
        Files.copy(zis, target.toPath());
    }
}
''', '''
public void unzip(InputStream src, File outDir) throws IOException {
    ZipInputStream zis = new ZipInputStream(src);
    ZipEntry entry;
    while ((entry = zis.getNextEntry()) != null) {
        File target = new File(outDir, entry.getName());
        if (!target.getCanonicalPath().startsWith(outDir.getCanonicalPath() + File.separator)) throw new IOException("bad entry");
        target.getParentFile().mkdirs();
        Files.copy(zis, target.toPath());
    }
}
'''),
    ("parsing", "java", '''
public Config read(Socket s) throws Exception {
    ObjectInputStream ois = new ObjectInputStream(s.getInputStream());
    Config cfg = (Config) ois.readObject();
    return cfg;
}
''', '''
public Config read(Socket s) throws Exception {
    try (Reader r = new InputStreamReader(s.getInputStream(), StandardCharsets.UTF_8)) {
        return gson.fromJson(r, Config.class);
    }
}
'''),
    ("parsing", "java", '''
public Document parse(String xml) throws Exception {
    SAXParserFactory f = SAXParserFactory.newInstance();
    XMLReader reader = f.newSAXParser().getXMLReader();
    return new SAXReader(reader).read(new StringReader(xml));
}
''', '''
public Document parse(String xml) throws Exception {
    SAXParserFactory f = SAXParserFactory.newInstance();
    f.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, true);
    f.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
    XMLReader reader = f.newSAXParser().getXMLReader();
    return new SAXReader(reader).read(new StringReader(xml));
}
'''),
    ("crypto", "java", '''
public OkHttpClient client() throws Exception {
    TrustManager[] all = new TrustManager[]{ new TrustEverything() };
    SSLContext ctx = SSLContext.getInstance("SSL");
    ctx.init(null, all, new SecureRandom());
    return new OkHttpClient.Builder().sslSocketFactory(ctx.getSocketFactory()).hostnameVerifier((h, s) -> true).build();
}
''', '''
public OkHttpClient client() {
    return new OkHttpClient.Builder().connectTimeout(10, TimeUnit.SECONDS).callTimeout(30, TimeUnit.SECONDS).build();
}
'''),
    ("sqli", "go", '''
func (h *Handler) Marks(w http.ResponseWriter, r *http.Request) {
	pupil := r.URL.Query().Get("pupil")
	rows, err := h.DB.QueryContext(r.Context(), fmt.Sprintf("SELECT subject, mark FROM marks WHERE pupil_id = %s", pupil))
	if err != nil {
		http.Error(w, "db", 500)
		return
	}
	writeRows(w, rows)
}
''', '''
func (h *Handler) Marks(w http.ResponseWriter, r *http.Request) {
	pupil := r.URL.Query().Get("pupil")
	rows, err := h.DB.QueryContext(r.Context(), "SELECT subject, mark FROM marks WHERE pupil_id = $1", pupil)
	if err != nil {
		http.Error(w, "db", 500)
		return
	}
	writeRows(w, rows)
}
'''),
    ("path", "go", '''
func serveUpload(w http.ResponseWriter, r *http.Request) {
	name := strings.TrimPrefix(r.URL.Path, "/u/")
	f, err := os.Open(uploadDir + "/" + name)
	if err != nil {
		http.NotFound(w, r)
		return
	}
	defer f.Close()
	io.Copy(w, f)
}
''', '''
func serveUpload(w http.ResponseWriter, r *http.Request) {
	name := strings.TrimPrefix(r.URL.Path, "/u/")
	if !filepath.IsLocal(name) {
		http.NotFound(w, r)
		return
	}
	http.ServeFileFS(w, r, os.DirFS(uploadDir), name)
}
'''),
    ("injection", "go", '''
func Thumb(c *gin.Context) {
	src := c.PostForm("src")
	cmd := exec.Command("bash", "-c", "ffmpeg -i "+src+" -frames:v 1 /tmp/t.png")
	if err := cmd.Run(); err != nil {
		c.Status(500)
		return
	}
	c.File("/tmp/t.png")
}
''', '''
func Thumb(c *gin.Context) {
	id, err := strconv.Atoi(c.PostForm("id"))
	if err != nil {
		c.Status(400)
		return
	}
	if err := thumbs.Make(c, id); err != nil {
		c.Status(500)
		return
	}
	c.File(thumbs.Path(id))
}
'''),
    ("sqli", "ruby", '''
  def index
    order = params[:order] || "name"
    @pupils = Pupil.where("school = '#{params[:school]}'").order(order)
    render json: @pupils
  end
''', '''
  def index
    order = %w[name grade].include?(params[:order]) ? params[:order] : "name"
    @pupils = Pupil.where(school: params[:school]).order(order)
    render json: @pupils
  end
'''),
    ("injection", "ruby", '''
  def archive
    dir = params[:dir]
    system("tar czf /tmp/out.tgz #{dir}")
    send_file "/tmp/out.tgz"
  end
''', '''
  def archive
    dir = current_user.folder_path
    system("tar", "czf", "/tmp/out.tgz", "--", dir)
    send_file "/tmp/out.tgz"
  end
'''),
]
