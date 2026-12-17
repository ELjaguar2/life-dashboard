import os, sqlite3, re, unicodedata, difflib

DB_PATH = os.environ.get("LD_DB", "/data/life.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS events(
  id INTEGER PRIMARY KEY, ts TEXT NOT NULL, category TEXT, action TEXT NOT NULL,
  note TEXT, value REAL, source TEXT DEFAULT 'api');
CREATE INDEX IF NOT EXISTS ix_events_action ON events(action, ts);
CREATE INDEX IF NOT EXISTS ix_events_cat ON events(category, ts);
CREATE TABLE IF NOT EXISTS aliases(
  alias TEXT PRIMARY KEY, action TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS recurring(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, action TEXT NOT NULL UNIQUE,
  every_days INTEGER NOT NULL, category TEXT, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS metrics(
  day TEXT NOT NULL, kind TEXT NOT NULL, value REAL, extra TEXT, source TEXT,
  PRIMARY KEY(day, kind));
CREATE TABLE IF NOT EXISTS goals(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL, target REAL NOT NULL,
  period TEXT NOT NULL, metric_or_action TEXT NOT NULL, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS projects(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, status TEXT DEFAULT 'active',
  last_progress TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS tasks(
  id INTEGER PRIMARY KEY, title TEXT NOT NULL, status TEXT DEFAULT 'todo',
  due TEXT, project_id INTEGER REFERENCES projects(id), done_at TEXT);
CREATE TABLE IF NOT EXISTS daily_scores(
  day TEXT PRIMARY KEY, score REAL, detail TEXT, streak INTEGER);
CREATE TABLE IF NOT EXISTS config(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS suggestions(
  day TEXT NOT NULL, slot TEXT NOT NULL, content TEXT, PRIMARY KEY(day, slot));
CREATE TABLE IF NOT EXISTS missions(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, status TEXT DEFAULT 'active');
CREATE TABLE IF NOT EXISTS mission_steps(
  id INTEGER PRIMARY KEY, mission_id INTEGER NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
  label TEXT NOT NULL, done INTEGER DEFAULT 0, done_at TEXT);
"""

DEFAULT_CONFIG = {
    "calories_goal": "2000", "protein_goal_g": "100", "sleep_goal_h": "8", "streak_window": "7",
    "demo": "1", "streak_min_score": "6", "ai_task_entity": "", "weather_entity": "", "w_sleep": "30", "w_goals": "30", "w_tasks": "25", "w_regularity": "15", "ai_auto": "0",
}

def connect():
    c = sqlite3.connect(DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c

def init():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    c = connect()
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA synchronous=NORMAL")
    c.executescript(SCHEMA)
    import sport, meals
    c.executescript(sport.SCHEMA)
    c.executescript(meals.SCHEMA)
    cols = [r[1] for r in c.execute("PRAGMA table_info(projects)")]
    if "est" not in [r[1] for r in c.execute("PRAGMA table_info(sport_loads)")]:   # migration 0.8.0
        c.execute("ALTER TABLE sport_loads ADD COLUMN est INTEGER DEFAULT 0")
    if "url" not in cols:                                   # migration 0.3.0
        c.execute("ALTER TABLE projects ADD COLUMN url TEXT")
    for k, v in DEFAULT_CONFIG.items():
        c.execute("INSERT OR IGNORE INTO config(key,value) VALUES(?,?)", (k, v))
    c.commit()
    sport.seed(c)
    c.close()

_STOP = set("le la les l un une des du de d j ai a as ete fait fais changer change changé "
            "derniere derniere fois quand cest est que qu quoi mon ma mes ce cette on y en et au aux"
            .split())

def norm(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9 ]+", " ", s.replace("'", " ")).strip()

def keywords(s):
    return " ".join(w for w in norm(s).split() if w not in _STOP)

def resolve_action(conn, text):
    """Action canonique la plus probable pour une phrase libre, ou None."""
    q, kw = norm(text), keywords(text)
    if not kw:
        return None
    names = {}   # forme mots-clés -> action canonique
    rows = list(conn.execute("SELECT DISTINCT action, action FROM events UNION SELECT action, action FROM recurring"))
    rows += list(conn.execute("SELECT alias, action FROM aliases"))
    for label, act in rows:
        k = keywords(label)
        if k:
            names[k] = act
    if kw in names:
        return names[kw]
    qt = set(kw.split())
    best, score = None, 0.0
    for k, act in names.items():
        nt = set(k.split())
        if nt <= qt or qt <= nt:                      # inclusion de mots-clés
            sc = 1.0 + len(nt & qt) / float(len(nt | qt))
        else:
            sc = 0.0
        if sc > score:
            best, score = act, sc
    if best:
        return best
    close = difflib.get_close_matches(kw, list(names), n=1, cutoff=0.7)
    if close:
        return names[close[0]]
    for w in qt:                                       # mot approchant (fautes, pluriel)
        c = difflib.get_close_matches(w, [x for k in names for x in k.split()], n=1, cutoff=0.8)
        if c:
            for k, act in names.items():
                if c[0] in k.split():
                    return act
    return None
