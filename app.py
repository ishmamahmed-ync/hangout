import math

from cs50 import SQL
from flask import Flask, flash, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

# Configure application
app = Flask(__name__)

# Configure session to use filesystem (instead of signed cookies)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

# Configure CS50 Library to use SQLite database
db = SQL("sqlite:///users.db")

HOBBIES = [
    "Reading", "Running", "Cooking", "Hiking", "Photography",
    "Chess", "Painting", "Music", "Gaming", "Yoga",
    "Cycling", "Dancing", "Gardening", "Movies", "Writing",
    "Board Games", "Coffee", "Swimming", "Travel", "Tennis",
]

# ZIP codes people can pick, with the middle of each area on the map
ZIPS = {
    "02138": {"name": "Harvard Square, Cambridge", "lat": 42.3736, "lng": -71.1190},
    "02139": {"name": "Central Square, Cambridge", "lat": 42.3640, "lng": -71.1040},
    "02140": {"name": "Porter Square, Cambridge", "lat": 42.3920, "lng": -71.1330},
    "02141": {"name": "East Cambridge", "lat": 42.3700, "lng": -71.0830},
    "02142": {"name": "Kendall Square, Cambridge", "lat": 42.3620, "lng": -71.0830},
    "02134": {"name": "Allston", "lat": 42.3560, "lng": -71.1310},
    "02135": {"name": "Brighton", "lat": 42.3480, "lng": -71.1570},
    "02163": {"name": "Harvard Business School, Allston", "lat": 42.3660, "lng": -71.1240},
    "02143": {"name": "Union Square, Somerville", "lat": 42.3810, "lng": -71.0990},
    "02144": {"name": "Davis Square, Somerville", "lat": 42.3990, "lng": -71.1220},
    "02215": {"name": "Fenway / Kenmore, Boston", "lat": 42.3470, "lng": -71.1010},
    "02446": {"name": "Brookline", "lat": 42.3430, "lng": -71.1220},
}


def current_user():
    """Return the logged-in user, or None if nobody is logged in"""
    if "user_id" not in session:
        return None
    rows = db.execute("SELECT * FROM users WHERE id = ?", session["user_id"])
    if len(rows) != 1:
        return None
    return rows[0]


def minutes_away(a, b):
    """Rough walking minutes between the middles of two users' ZIP codes.
    Returns 0 for the same ZIP code, or None if either has no ZIP code."""
    if a["zip"] not in ZIPS or b["zip"] not in ZIPS:
        return None
    if a["zip"] == b["zip"]:
        return 0

    # Around Boston, 1 degree of latitude is about 111 km and 1 degree of longitude about 82 km
    km_north = (ZIPS[a["zip"]]["lat"] - ZIPS[b["zip"]]["lat"]) * 111
    km_east = (ZIPS[a["zip"]]["lng"] - ZIPS[b["zip"]]["lng"]) * 82
    km = math.sqrt(km_north ** 2 + km_east ** 2)

    # Walking at 5 km/h takes 12 minutes per km
    return max(1, round(km * 12))


def describe(me, other):
    """What one user may see about another: name, ZIP code, minutes away and shared hobbies"""
    shared = []
    for hobby in me["hobbies"].split(","):
        if hobby != "" and hobby in other["hobbies"].split(","):
            shared.append(hobby)

    # A short line saying where they are: only their ZIP code and rough distance
    minutes = minutes_away(me, other)
    if other["zip"] == "":
        where = "No ZIP code yet"
    elif minutes is None or minutes == 0:
        where = other["zip"]
    else:
        where = other["zip"] + f" · about {minutes} min away"

    # Travel time shown next to their name
    if minutes is None:
        time = ""
    elif minutes == 0:
        time = "< 10 min walk"
    else:
        time = f"{minutes} min walk"

    return {"id": other["id"], "name": other["username"], "zip": other["zip"],
            "minutes": minutes, "where": where, "time": time, "shared": shared}


def add_to_map(spots, person, kind):
    """Group people by ZIP code for the map: one circle per ZIP code for friends, one for strangers"""
    if person["zip"] not in ZIPS:
        return
    key = person["zip"] + kind
    if key not in spots:
        lat = ZIPS[person["zip"]]["lat"]
        lng = ZIPS[person["zip"]]["lng"]
        # If friends already have a circle in this ZIP code, put strangers just beside it so both show
        if kind == "stranger" and person["zip"] + "friend" in spots:
            lng = lng + 0.006
        spots[key] = {"zip": person["zip"], "kind": kind, "lat": lat, "lng": lng, "names": []}
    spots[key]["names"].append(person["name"].capitalize())


def by_distance(person):
    """Sort key: closest first, people with no distance last"""
    if person["minutes"] is None:
        return 9999
    return person["minutes"]


def by_match(person):
    """Sort key: most shared hobbies first, then closest"""
    return (-len(person["shared"]), by_distance(person))


@app.route("/", methods=["GET", "POST"])
def index():
    """Log in"""
    if request.method == "POST":
        username = request.form.get("username").strip().lower()
        rows = db.execute("SELECT * FROM users WHERE username = ?", username)

        if len(rows) != 1 or not check_password_hash(rows[0]["password"], request.form.get("password")):
            flash("Wrong username or password.")
            return render_template("index.html")

        session["user_id"] = rows[0]["id"]
        return redirect("/home")

    if current_user():
        return redirect("/home")
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    """Create an account"""
    if request.method == "POST":
        username = request.form.get("username").strip().lower()
        password = request.form.get("password")

        if not username or not password:
            flash("Please fill in both fields.")
            return render_template("pages/register.html")

        try:
            user_id = db.execute("INSERT INTO users (username, password) VALUES (?, ?)",
                                 username, generate_password_hash(password))
        except ValueError:
            flash("That username is taken.")
            return render_template("pages/register.html")

        session["user_id"] = user_id
        flash("Welcome! Pick your hobbies and your ZIP code to find people nearby.")
        return redirect("/profile")

    return render_template("pages/register.html")


@app.route("/logout")
def logout():
    """Log out"""
    session.clear()
    return redirect("/")


@app.route("/home")
def home():
    """Show friends, pokes and people nearby"""
    me = current_user()
    if not me:
        return redirect("/")

    spots = {}

    friends = []
    rows = db.execute("SELECT * FROM users WHERE id IN (SELECT friend_id FROM friends WHERE user_id = ?)", me["id"])
    for row in rows:
        person = describe(me, row)
        friends.append(person)
        add_to_map(spots, person, "friend")
    friends.sort(key=by_distance)

    others = []
    rows = db.execute("SELECT * FROM users WHERE id != ? AND id NOT IN (SELECT friend_id FROM friends WHERE user_id = ?)",
                      me["id"], me["id"])
    for row in rows:
        person = describe(me, row)
        others.append(person)
        add_to_map(spots, person, "stranger")
    others.sort(key=by_match)

    poked_me = db.execute("SELECT id, username FROM users WHERE id IN (SELECT sender FROM pokes WHERE receiver = ?)", me["id"])

    i_poked = []
    for row in db.execute("SELECT receiver FROM pokes WHERE sender = ?", me["id"]):
        i_poked.append(row["receiver"])

    return render_template("pages/home.html", me=me, friends=friends, others=others, poked_me=poked_me, i_poked=i_poked,
                           spots=list(spots.values()), my_zip=ZIPS.get(me["zip"]))


@app.route("/profile", methods=["GET", "POST"])
def profile():
    """Edit hobbies, phone number and ZIP code"""
    me = current_user()
    if not me:
        return redirect("/")

    if request.method == "POST":
        hobbies = request.form.getlist("hobbies")
        if len(hobbies) > 5:
            flash("Please pick at most 5 hobbies.")
            return redirect("/profile")
        for hobby in hobbies:
            if hobby not in HOBBIES:
                flash("Invalid hobby.")
                return redirect("/profile")

        zip_code = request.form.get("zip")
        if zip_code not in ZIPS:
            zip_code = ""

        db.execute("UPDATE users SET phone = ?, zip = ?, hobbies = ? WHERE id = ?",
                   request.form.get("phone").strip(), zip_code, ",".join(hobbies), me["id"])
        flash("Profile saved.")
        return redirect("/home")

    return render_template("pages/profile.html", me=me, hobbies=HOBBIES, mine=me["hobbies"].split(","), zips=ZIPS)


@app.route("/add", methods=["POST"])
def add():
    """Add a friend"""
    me = current_user()
    if not me:
        return redirect("/")

    friend_id = int(request.form.get("id"))
    rows = db.execute("SELECT * FROM friends WHERE user_id = ? AND friend_id = ?", me["id"], friend_id)
    if len(rows) == 0 and friend_id != me["id"]:
        db.execute("INSERT INTO friends (user_id, friend_id) VALUES (?, ?)", me["id"], friend_id)
        db.execute("INSERT INTO friends (user_id, friend_id) VALUES (?, ?)", friend_id, me["id"])
    return redirect("/home")


@app.route("/poke", methods=["POST"])
def poke():
    """Poke someone, or poke them back"""
    me = current_user()
    if not me:
        return redirect("/")

    other_id = int(request.form.get("id"))

    # Poking someone back clears their poke to you
    db.execute("DELETE FROM pokes WHERE sender = ? AND receiver = ?", other_id, me["id"])

    rows = db.execute("SELECT * FROM pokes WHERE sender = ? AND receiver = ?", me["id"], other_id)
    if len(rows) == 0 and other_id != me["id"]:
        db.execute("INSERT INTO pokes (sender, receiver) VALUES (?, ?)", me["id"], other_id)

    flash("Poked!")
    return redirect("/home")


@app.route("/messages", methods=["GET", "POST"])
def messages():
    """All conversations in one place, with the selected one open"""
    me = current_user()
    if not me:
        return redirect("/")

    if request.method == "POST":
        other_id = int(request.form.get("id"))
        body = request.form.get("body").strip()
        if body != "":
            db.execute("INSERT INTO messages (sender, receiver, body) VALUES (?, ?, ?)", me["id"], other_id, body)
        return redirect(f"/messages?id={other_id}")

    # Everyone I've messaged with, most recent conversation first
    conversations = []
    seen = []
    rows = db.execute("SELECT * FROM messages WHERE sender = ? OR receiver = ? ORDER BY id DESC", me["id"], me["id"])
    for row in rows:
        if row["sender"] == me["id"]:
            other_id = row["receiver"]
        else:
            other_id = row["sender"]
        if other_id not in seen:
            seen.append(other_id)
            person = db.execute("SELECT username FROM users WHERE id = ?", other_id)
            if len(person) == 1:
                conversations.append({"id": other_id, "name": person[0]["username"], "last": row["body"]})

    # Open the person from the link, or else the most recent conversation
    selected = request.args.get("id")
    if not selected and len(conversations) > 0:
        selected = conversations[0]["id"]

    other = None
    chat = []
    if selected:
        rows = db.execute("SELECT * FROM users WHERE id = ? AND id != ?", selected, me["id"])
        if len(rows) == 1:
            other = describe(me, rows[0])
            chat = db.execute("SELECT * FROM messages WHERE (sender = ? AND receiver = ?) OR (sender = ? AND receiver = ?) ORDER BY id",
                              me["id"], other["id"], other["id"], me["id"])
            # Starting a new conversation: show the person at the top of the list
            if other["id"] not in seen:
                conversations.insert(0, {"id": other["id"], "name": other["name"], "last": ""})

    return render_template("pages/messages.html", me=me, conversations=conversations, other=other, chat=chat)
