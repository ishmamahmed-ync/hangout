import json
import math
import os
import secrets
import sqlite3
import urllib.parse
import urllib.request

from flask import Flask, flash, redirect, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
# Set a SECRET_KEY environment variable on your server; otherwise a random one is made at startup
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(16)
DB = os.path.join(os.path.dirname(__file__), "users.db")

HOBBIES = [
    "Reading", "Running", "Cooking", "Hiking", "Photography",
    "Chess", "Painting", "Music", "Gaming", "Yoga",
    "Cycling", "Dancing", "Gardening", "Movies", "Writing",
    "Board Games", "Coffee", "Swimming", "Travel", "Tennis",
]

# name, phone, address, lat, lng, hobbies
SAMPLES = [
    ("ishmam",  "617-555-0100", "Harvard Yard, Cambridge",          42.3744, -71.1169, "Reading,Photography,Coffee,Travel,Movies"),
    # Ishmam's friends
    ("ali",     "617-555-0101", "Harvard Square, Cambridge",        42.3736, -71.1190, "Coffee,Gaming,Movies,Running,Music"),
    ("vicente", "617-555-0102", "Central Square, Cambridge",        42.3653, -71.1037, "Travel,Cycling,Photography,Cooking,Music"),
    ("aino",    "617-555-0103", "Inman Square, Cambridge",          42.3741, -71.1010, "Reading,Hiking,Photography,Yoga,Writing"),
    ("aaron",   "617-555-0104", "Porter Square, Cambridge",         42.3884, -71.1191, "Chess,Board Games,Movies,Tennis,Gaming"),
    ("bidisha", "617-555-0105", "Kendall Square, Cambridge",        42.3625, -71.0862, "Reading,Painting,Coffee,Dancing,Travel"),
    ("kate",    "617-555-0106", "Barry's Corner, Allston",          42.3640, -71.1300, "Swimming,Running,Coffee,Hiking,Movies"),
    ("rita",    "617-555-0107", "Harvard Ave, Allston",             42.3530, -71.1320, "Cooking,Gardening,Photography,Music,Dancing"),
    ("kanad",   "617-555-0108", "Harvard Business School, Allston", 42.3655, -71.1220, "Chess,Reading,Travel,Writing,Cycling"),
    # Other people nearby
    ("jordan",  "617-555-0109", "Packard's Corner, Allston",        42.3519, -71.1250, "Movies,Coffee,Photography,Board Games,Tennis"),
    ("mei",     "617-555-0110", "Union Square, Allston",            42.3530, -71.1370, "Yoga,Painting,Gardening,Reading,Coffee"),
    ("diego",   "617-555-0111", "Mass Ave & Prospect St, Cambridge", 42.3667, -71.1060, "Running,Cycling,Gaming,Music,Travel"),
    ("zara",    "617-555-0112", "Mount Auburn St, Cambridge",       42.3725, -71.1220, "Writing,Reading,Movies,Dancing,Photography"),
    ("felix",   "617-555-0113", "Western Ave, Allston",             42.3625, -71.1340, "Tennis,Swimming,Hiking,Chess,Cooking"),
    ("hana",    "617-555-0114", "Kirkland St, Cambridge",           42.3770, -71.1120, "Coffee,Travel,Painting,Board Games,Yoga"),
]
SAMPLE_FRIENDS = [("ishmam", f) for f in ["ali", "vicente", "aino", "aaron", "bidisha", "kate", "rita", "kanad"]]


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as con:
        con.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT,
                phone TEXT DEFAULT '', address TEXT DEFAULT '',
                lat REAL, lng REAL, hobbies TEXT DEFAULT '');
            CREATE TABLE IF NOT EXISTS friends (user_id INTEGER, friend_id INTEGER, UNIQUE(user_id, friend_id));
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY, sender INTEGER, receiver INTEGER, body TEXT,
                sent_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS pokes (sender INTEGER, receiver INTEGER, UNIQUE(sender, receiver));
        """)
        if con.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            pw = generate_password_hash("password")
            for name, phone, address, lat, lng, hobbies in SAMPLES:
                con.execute("INSERT INTO users (username, password, phone, address, lat, lng, hobbies) VALUES (?,?,?,?,?,?,?)",
                            (name, pw, phone, address, lat, lng, hobbies))
            for a, b in SAMPLE_FRIENDS:
                ida = con.execute("SELECT id FROM users WHERE username=?", (a,)).fetchone()[0]
                idb = con.execute("SELECT id FROM users WHERE username=?", (b,)).fetchone()[0]
                con.execute("INSERT INTO friends VALUES (?,?), (?,?)", (ida, idb, idb, ida))
            # Kate has poked Ishmam, so the poke feature shows up straight away
            con.execute("INSERT INTO pokes SELECT k.id, i.id FROM users k, users i WHERE k.username='kate' AND i.username='ishmam'")


def current_user():
    if "user_id" not in session:
        return None
    return db().execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()


def geocode(address):
    """Turn an address into (lat, lng) using OpenStreetMap. Returns (None, None) if not found."""
    url = "https://nominatim.openstreetmap.org/search?format=json&limit=1&q=" + urllib.parse.quote(address)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "nearby-friends-demo"})
        result = json.load(urllib.request.urlopen(req, timeout=5))
        return float(result[0]["lat"]), float(result[0]["lon"])
    except Exception:
        return None, None


def minutes_away(a, b):
    """Walking minutes between two users (straight line, ~5 km/h). Only the number is ever shown."""
    if a["lat"] is None or b["lat"] is None:
        return None
    dlat = math.radians(b["lat"] - a["lat"])
    dlng = math.radians(b["lng"] - a["lng"])
    h = math.sin(dlat / 2) ** 2 + math.cos(math.radians(a["lat"])) * math.cos(math.radians(b["lat"])) * math.sin(dlng / 2) ** 2
    km = 6371 * 2 * math.asin(math.sqrt(h))
    return max(1, round(km * 12))


def describe(me, other):
    """What one user may see about another: name, minutes away, shared hobbies. Never the address."""
    mine = set(filter(None, me["hobbies"].split(",")))
    theirs = set(filter(None, other["hobbies"].split(",")))
    return {"id": other["id"], "name": other["username"],
            "minutes": minutes_away(me, other), "shared": sorted(mine & theirs)}


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        user = db().execute("SELECT * FROM users WHERE username=?", (request.form["username"].strip().lower(),)).fetchone()
        if user and check_password_hash(user["password"], request.form["password"]):
            session["user_id"] = user["id"]
            return redirect("/home")
        flash("Wrong username or password.")
    elif current_user():
        return redirect("/home")
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip().lower()
        try:
            with db() as con:
                cur = con.execute("INSERT INTO users (username, password) VALUES (?,?)",
                                  (username, generate_password_hash(request.form["password"])))
            session["user_id"] = cur.lastrowid
            flash("Welcome! Pick your hobbies and add your address to find people nearby.")
            return redirect("/profile")
        except sqlite3.IntegrityError:
            flash("That username is taken.")
    return render_template("pages/register.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/home")
def home():
    me = current_user()
    if not me:
        return redirect("/")
    con = db()
    friend_rows = con.execute("SELECT u.* FROM users u JOIN friends f ON u.id=f.friend_id WHERE f.user_id=?", (me["id"],)).fetchall()
    other_rows = con.execute("SELECT * FROM users WHERE id!=? AND id NOT IN (SELECT friend_id FROM friends WHERE user_id=?)",
                             (me["id"], me["id"])).fetchall()
    friends = sorted((describe(me, u) for u in friend_rows), key=lambda p: p["minutes"] or 9999)
    # Best matches first: most shared hobbies, then closest
    others = sorted((describe(me, u) for u in other_rows), key=lambda p: (-len(p["shared"]), p["minutes"] or 9999))
    poked_me = con.execute("SELECT u.id, u.username FROM users u JOIN pokes p ON u.id=p.sender WHERE p.receiver=?", (me["id"],)).fetchall()
    i_poked = {r[0] for r in con.execute("SELECT receiver FROM pokes WHERE sender=?", (me["id"],))}
    return render_template("pages/home.html", me=me, friends=friends, others=others, poked_me=poked_me, i_poked=i_poked)


@app.route("/profile", methods=["GET", "POST"])
def profile():
    me = current_user()
    if not me:
        return redirect("/")
    if request.method == "POST":
        hobbies = [h for h in request.form.getlist("hobbies") if h in HOBBIES][:5]
        address = request.form["address"].strip()
        lat, lng = me["lat"], me["lng"]
        if address and address != me["address"]:
            lat, lng = geocode(address)
            if lat is None:
                flash("We couldn't find that address, so distances may be missing.")
        with db() as con:
            con.execute("UPDATE users SET phone=?, address=?, lat=?, lng=?, hobbies=? WHERE id=?",
                        (request.form["phone"].strip(), address, lat, lng, ",".join(hobbies), me["id"]))
        flash("Profile saved.")
        return redirect("/home")
    return render_template("pages/profile.html", me=me, hobbies=HOBBIES, mine=me["hobbies"].split(","))


@app.route("/poke/<int:other_id>", methods=["POST"])
def poke(other_id):
    me = current_user()
    if me and other_id != me["id"]:
        with db() as con:
            con.execute("INSERT OR IGNORE INTO pokes VALUES (?,?)", (me["id"], other_id))
            # Poking someone back clears their poke to you
            con.execute("DELETE FROM pokes WHERE sender=? AND receiver=?", (other_id, me["id"]))
        flash("Poked!")
    return redirect("/home")


@app.route("/add/<int:friend_id>", methods=["POST"])
def add_friend(friend_id):
    me = current_user()
    if me and friend_id != me["id"]:
        with db() as con:
            con.execute("INSERT OR IGNORE INTO friends VALUES (?,?)", (me["id"], friend_id))
            con.execute("INSERT OR IGNORE INTO friends VALUES (?,?)", (friend_id, me["id"]))
    return redirect("/home")


@app.route("/chat/<int:other_id>", methods=["GET", "POST"])
def chat(other_id):
    me = current_user()
    if not me:
        return redirect("/")
    con = db()
    other = con.execute("SELECT * FROM users WHERE id=?", (other_id,)).fetchone()
    if not other:
        return redirect("/home")
    if request.method == "POST" and request.form["body"].strip():
        with con:
            con.execute("INSERT INTO messages (sender, receiver, body) VALUES (?,?,?)",
                        (me["id"], other_id, request.form["body"].strip()))
        return redirect(f"/chat/{other_id}")
    messages = con.execute("""SELECT * FROM messages WHERE (sender=? AND receiver=?) OR (sender=? AND receiver=?)
                              ORDER BY id""", (me["id"], other_id, other_id, me["id"])).fetchall()
    return render_template("pages/chat.html", me=me, other=describe(me, other), messages=messages)


init_db()

if __name__ == "__main__":
    app.run(debug=True)
