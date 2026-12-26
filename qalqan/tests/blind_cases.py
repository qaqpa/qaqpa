"""Слепой набор: написан после заморозки обучающих данных, модель по нему не настраивалась.

Пары «уязвимо / безопасно» и обычные функции (ORDINARY), на которых модель должна молчать.
"""

CASES: list[tuple[str, str, str, str]] = [
    ("sqli", "python", '''
def top_scores(level):
    con = sqlite3.connect("quiz.db")
    return con.execute("SELECT nick, points FROM results WHERE level = {} ORDER BY points DESC LIMIT 10".format(level)).fetchall()
''', '''
def top_scores(level):
    con = sqlite3.connect("quiz.db")
    return con.execute("SELECT nick, points FROM results WHERE level = ? ORDER BY points DESC LIMIT 10", (level,)).fetchall()
'''),
    ("injection", "python", '''
@app.post("/thumbnail")
def thumbnail():
    source = request.json["video"]
    command = f"ffmpeg -y -ss 3 -i {source} -frames:v 1 thumb.jpg"
    subprocess.run(command, shell=True, timeout=30)
    return send_file("thumb.jpg")
''', '''
@app.post("/thumbnail")
def thumbnail():
    source = Video.query.get_or_404(request.json["id"]).local_path
    subprocess.run(["ffmpeg", "-y", "-ss", "3", "-i", source, "-frames:v", "1", "thumb.jpg"], timeout=30)
    return send_file("thumb.jpg")
'''),
    ("path", "python", '''
@app.route("/avatar/<path:who>")
def avatar(who):
    picture = os.path.join(app.root_path, "avatars", who)
    if not os.path.exists(picture):
        picture = "avatars/default.png"
    return Response(open(picture, "rb").read(), mimetype="image/png")
''', '''
@app.route("/avatar/<int:user_id>")
def avatar(user_id):
    picture = os.path.join(app.root_path, "avatars", f"{user_id}.png")
    if not os.path.exists(picture):
        picture = "avatars/default.png"
    return send_file(picture, mimetype="image/png")
'''),
    ("parsing", "python", '''
def restore_progress(self, blob):
    state = pickle.loads(zlib.decompress(base64.b64decode(blob)))
    self.level = state["level"]
    self.coins = state["coins"]
''', '''
def restore_progress(self, blob):
    state = json.loads(zlib.decompress(base64.b64decode(blob), bufsize=65536))
    self.level = int(state["level"])
    self.coins = int(state["coins"])
'''),
    ("ssrf", "python", '''
@app.route("/preview")
def link_preview():
    link = request.args["link"]
    page = requests.get(link, timeout=8)
    soup = BeautifulSoup(page.text, "html.parser")
    return jsonify(title=soup.title.string)
''', '''
@app.route("/preview")
def link_preview():
    post = Post.query.get_or_404(request.args.get("post", type=int))
    return jsonify(title=post.cached_title)
'''),
    ("crypto", "python", '''
def check_password(self, attempt):
    return hashlib.md5((attempt + "salt").encode()).hexdigest() == self.password_md5
''', '''
def check_password(self, attempt):
    return bcrypt.checkpw(attempt.encode(), self.password_hash)
'''),
    ("crypto", "python", '''
def get_client():
    openai_key = "sk-proj-9f8a7b6c5d4e3f2a1b0c"
    return OpenAI(api_key=openai_key)
''', '''
def get_client():
    return OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
'''),
    ("access", "python", '''
@app.route("/api/grades/<int:grade_id>", methods=["DELETE"])
def remove_grade(grade_id):
    Grade.query.filter_by(id=grade_id).delete()
    db.session.commit()
    return "", 204
''', '''
@app.route("/api/grades/<int:grade_id>", methods=["DELETE"])
@login_required
def remove_grade(grade_id):
    grade = Grade.query.get_or_404(grade_id)
    if grade.teacher_id != current_user.id:
        abort(403)
    db.session.delete(grade)
    db.session.commit()
    return "", 204
'''),
    ("sqli", "js", '''
async function loadLessons(ctx) {
  const { subject, day } = ctx.request.query;
  const sql = `select * from lessons where subject = '${subject}' and weekday = ${day}`;
  const { rows } = await client.query(sql);
  ctx.body = rows;
}
''', '''
async function loadLessons(ctx) {
  const { subject, day } = ctx.request.query;
  const { rows } = await client.query('select * from lessons where subject = $1 and weekday = $2', [subject, Number(day)]);
  ctx.body = rows;
}
'''),
    ("xss", "js", '''
function showGreeting() {
  const params = new URLSearchParams(window.location.search);
  const who = params.get('name') || 'гость';
  document.querySelector('#hello').innerHTML = 'Сәлем, <i>' + who + '</i>!';
}
''', '''
function showGreeting() {
  const params = new URLSearchParams(window.location.search);
  const who = params.get('name') || 'гость';
  document.querySelector('#hello').textContent = 'Сәлем, ' + who + '!';
}
'''),
    ("xss", "js", '''
app.get('/search', (req, res) => {
  const term = req.query.q;
  const hits = index.search(term);
  res.type('html').send(`<h2>Нәтиже: ${term}</h2><ul>${hits.map((h) => `<li>${h.title}</li>`).join('')}</ul>`);
});
''', '''
app.get('/search', (req, res) => {
  const term = req.query.q;
  const hits = index.search(term);
  res.render('search', { term, hits });
});
'''),
    ("injection", "js", '''
ipcMain.handle('open-folder', (event, folder) => {
  return new Promise((resolve) => {
    require('child_process').exec(`explorer "${folder}"`, () => resolve(true));
  });
});
''', '''
ipcMain.handle('open-folder', (event, id) => {
  const folder = projects.get(id)?.folder;
  return folder ? shell.openPath(folder) : false;
});
'''),
    ("path", "js", '''
app.get('/download', (req, res) => {
  const wanted = req.query.file;
  const stream = fs.createReadStream(`${__dirname}/reports/${wanted}`);
  stream.on('error', () => res.status(404).end());
  stream.pipe(res);
});
''', '''
app.get('/download', (req, res) => {
  const wanted = REPORTS.find((r) => r.id === req.query.id);
  if (!wanted) return res.status(404).end();
  res.download(wanted.absolutePath);
});
'''),
    ("proto", "js", '''
function setSetting(settings, dotted, value) {
  const parts = dotted.split('.');
  const last = parts.pop();
  let node = settings;
  for (const p of parts) {
    if (!node[p]) node[p] = {};
    node = node[p];
  }
  node[last] = value;
}
''', '''
function setSetting(settings, name, value) {
  if (!KNOWN_SETTINGS.includes(name)) throw new Error('unknown setting');
  settings.set(name, value);
}
'''),
    ("crypto", "js", '''
async function signUp(req, res) {
  const { email, password } = req.body;
  await User.create({ email, password });
  const sessionId = Date.now() + '-' + Math.random();
  sessions[sessionId] = email;
  res.cookie('sid', sessionId).end();
}
''', '''
async function signUp(req, res) {
  const { email, password } = req.body;
  await User.create({ email, passwordHash: await argon2.hash(password) });
  const sessionId = crypto.randomUUID();
  await store.set(sessionId, email, { ttl: 3600 });
  res.cookie('sid', sessionId, { httpOnly: true, secure: true, sameSite: 'lax' }).end();
}
'''),
    ("access", "js", '''
exports.updateOrder = async (req, res) => {
  const order = await Order.findOne({ where: { id: req.params.orderId } });
  await order.update(req.body);
  res.json(order);
};
''', '''
exports.updateOrder = async (req, res) => {
  const order = await Order.findOne({ where: { id: req.params.orderId, userId: req.user.id } });
  if (!order) return res.status(404).end();
  await order.update({ address: req.body.address });
  res.json(order);
};
'''),
    ("ssrf", "js", '''
export async function POST(request) {
  const { webhook, payload } = await request.json();
  const reply = await fetch(webhook, { method: 'POST', body: JSON.stringify(payload) });
  return Response.json({ status: reply.status, text: await reply.text() });
}
''', '''
export async function POST(request) {
  const { payload } = await request.json();
  const reply = await fetch(process.env.WEBHOOK, { method: 'POST', body: JSON.stringify(payload) });
  return Response.json({ status: reply.status });
}
'''),
    ("sqli", "java", '''
@GetMapping("/students")
public List<Student> byCity(@RequestParam String city) {
    String sql = "SELECT id, full_name FROM students WHERE city = '" + city + "'";
    return jdbcTemplate.query(sql, new StudentMapper());
}
''', '''
@GetMapping("/students")
public List<Student> byCity(@RequestParam String city) {
    String sql = "SELECT id, full_name FROM students WHERE city = ?";
    return jdbcTemplate.query(sql, new StudentMapper(), city);
}
'''),
    ("injection", "java", '''
public String diskUsage(String folder) throws IOException {
    String[] cmd = {"/bin/bash", "-c", "du -sh " + folder};
    Process process = Runtime.getRuntime().exec(cmd);
    return new String(process.getInputStream().readAllBytes());
}
''', '''
public String diskUsage(Path folder) throws IOException {
    try (Stream<Path> files = Files.walk(folder)) {
        long total = files.filter(Files::isRegularFile).mapToLong(p -> p.toFile().length()).sum();
        return total / 1024 + " KB";
    }
}
'''),
    ("path", "java", '''
@GetMapping("/img/{name}")
public byte[] image(@PathVariable String name) throws IOException {
    FileInputStream in = new FileInputStream("/srv/images/" + name);
    return IOUtils.toByteArray(in);
}
''', '''
@GetMapping("/img/{id}")
public byte[] image(@PathVariable long id) throws IOException {
    Image image = images.findById(id).orElseThrow();
    return Files.readAllBytes(image.getStoredPath());
}
'''),
    ("crypto", "java", '''
fun hashPin(pin: String): String {
    val md = MessageDigest.getInstance("SHA-1")
    return Base64.encodeToString(md.digest(pin.toByteArray()), Base64.DEFAULT)
}
''', '''
fun hashPin(pin: String, salt: ByteArray): ByteArray {
    val spec = PBEKeySpec(pin.toCharArray(), salt, 310000, 256)
    return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).encoded
}
'''),
    ("sqli", "go", '''
func FindTeacher(db *sql.DB, phone string) (*Teacher, error) {
	row := db.QueryRow("SELECT id, name FROM teachers WHERE phone = '" + phone + "' LIMIT 1")
	t := &Teacher{}
	return t, row.Scan(&t.ID, &t.Name)
}
''', '''
func FindTeacher(db *sql.DB, phone string) (*Teacher, error) {
	row := db.QueryRow("SELECT id, name FROM teachers WHERE phone = $1 LIMIT 1", phone)
	t := &Teacher{}
	return t, row.Scan(&t.ID, &t.Name)
}
'''),
    ("ssrf", "go", '''
func fetchFeed(w http.ResponseWriter, r *http.Request) {
	feed := r.FormValue("feed")
	res, err := http.DefaultClient.Get(feed)
	if err != nil {
		http.Error(w, "unavailable", http.StatusBadGateway)
		return
	}
	defer res.Body.Close()
	io.Copy(w, res.Body)
}
''', '''
func fetchFeed(w http.ResponseWriter, r *http.Request) {
	feed, ok := feeds[r.FormValue("feed")]
	if !ok {
		http.NotFound(w, r)
		return
	}
	w.Header().Set("Content-Type", "application/xml")
	w.Write(feed.Cached())
}
'''),
    ("xss", "ruby", '''
  def notice_banner(user)
    "<div class='banner'>Welcome back, #{user.nickname}!</div>".html_safe
  end
''', '''
  def notice_banner(user)
    tag.div("Welcome back, #{user.nickname}!", class: "banner")
  end
'''),
]

ORDINARY: list[tuple[str, str]] = [
    ("python", '''
def average(marks):
    if not marks:
        return 0
    total = sum(m.value * m.weight for m in marks)
    return round(total / sum(m.weight for m in marks), 2)
'''),
    ("python", '''
def move_snake(self):
    head = self.body[0] + self.direction
    self.body.insert(0, head)
    if head == self.food:
        self.food = Vector2(random.randint(0, 19), random.randint(0, 19))
        self.score += 1
    else:
        self.body.pop()
'''),
    ("python", '''
def export_table(rows, target):
    with open(target, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["name", "class", "mark"])
        for r in rows:
            writer.writerow([r.name, r.grade, r.mark])
'''),
    ("python", '''
@app.route("/")
def index():
    news = News.query.order_by(News.created.desc()).limit(5).all()
    return render_template("index.html", news=news)
'''),
    ("js", '''
export function useTimer(seconds) {
  const [left, setLeft] = useState(seconds);
  useEffect(() => {
    const id = setInterval(() => setLeft((x) => Math.max(0, x - 1)), 1000);
    return () => clearInterval(id);
  }, []);
  return left;
}
'''),
    ("js", '''
function drawGrid(ctx, w, h, cell) {
  ctx.strokeStyle = `hsl(${hue}, 40%, 60%)`;
  for (let x = 0; x <= w; x += cell) {
    ctx.moveTo(x, 0);
    ctx.lineTo(x, h);
  }
  ctx.stroke();
}
'''),
    ("js", '''
function groupByClass(pupils) {
  const out = new Map();
  for (const p of pupils) {
    if (!out.has(p.grade)) out.set(p.grade, []);
    out.get(p.grade).push(p);
  }
  return out;
}
'''),
    ("js", '''
export default function Card({ lesson, onOpen }) {
  return (
    <button className="card" onClick={() => onOpen(lesson.id)}>
      <h3>{lesson.title}</h3>
      <p>{lesson.teacher}</p>
    </button>
  );
}
'''),
    ("java", '''
@Override
public void onBindViewHolder(Holder holder, int position) {
    Lesson lesson = lessons.get(position);
    holder.title.setText(lesson.getTitle());
    holder.time.setText(lesson.getStart() + " - " + lesson.getEnd());
}
'''),
    ("java", '''
public int countVowels(String text) {
    int n = 0;
    for (char c : text.toLowerCase().toCharArray()) {
        if ("aeiou".indexOf(c) >= 0) n++;
    }
    return n;
}
'''),
    ("go", '''
func Median(values []float64) float64 {
	s := append([]float64(nil), values...)
	sort.Float64s(s)
	if len(s)%2 == 1 {
		return s[len(s)/2]
	}
	return (s[len(s)/2-1] + s[len(s)/2]) / 2
}
'''),
    ("ruby", '''
  def full_name
    [last_name, first_name, patronymic].compact.join(" ")
  end
'''),
]
