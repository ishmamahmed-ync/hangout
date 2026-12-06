import math

import requests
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


def current_user():
    """Return the logged-in user, or None if nobody is logged in"""
    if "user_id" not in session:
        return None
    rows = db.execute("SELECT * FROM users WHERE id = ?", session["user_id"])
    if len(rows) != 1:
        return None
    return rows[0]


def lookup(address):
    """Look up an address on OpenStreetMap and return its [latitude, longitude], or None"""
    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": address, "format": "json", "limit": 1},
            headers={"User-Agent": "hangout-cs50-project"},
        )
        response.raise_for_status()
        results = response.json()
        return [float(results[0]["lat"]), float(results[0]["lon"])]
    except (KeyError, IndexError, requests.RequestException, ValueError):
        return None


def minutes_away(a, b):
    """Walking minutes between two users, or None if either has no address"""
    if a["lat"] is None or b["lat"] is None:
        return None

    # Around Boston, 1 degree of latitude is about 111 km and 1 degree of longitude about 82 km
    km_north = (a["lat"] - b["lat"]) * 111
    km_east = (a["lng"] - b["lng"]) * 82
    km = math.sqrt(km_north ** 2 + km_east ** 2)

    # Walking at 5 km/h takes 12 minutes per km
    return max(1, round(km * 12))


def describe(me, other):
    """What one user may see about another: name, minutes away and shared hobbies. Never the address."""
    shared = []
    for hobby in me["hobbies"].split(","):
        if hobby != "" and hobby in other["hobbies"].split(","):
            shared.append(hobby)
    return {"id": other["id"], "name": other["username"], "minutes": minutes_away(me, other), "shared": shared}


def map_spot(row, person, kind):
    """A rough map position for one person, never their exact address.
    Their position is rounded to 2 decimal places (about 1 km), then nudged a little
    based on their id so that circles don't all sit on top of each other."""
    if row["lat"] is None:
        return None
    lat = round(row["lat"], 2) + (row["id"] * 3 % 7 - 3) * 0.001
    lng = round(row["lng"], 2) + (row["id"] * 5 % 7 - 3) * 0.0013

    label = person["name"].capitalize()
    if person["minutes"] is not None:
        label = label + f" · {person['minutes']} min"
    return {"lat": round(lat, 4), "lng": round(lng, 4), "kind": kind, "label": label}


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
        flash("Welcome! Pick your hobbies and add your address to find people nearby.")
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

    spots = []

    friends = []
    rows = db.execute("SELECT * FROM users WHERE id IN (SELECT friend_id FROM friends WHERE user_id = ?)", me["id"])
    for row in rows:
        person = describe(me, row)
        friends.append(person)
        spot = map_spot(row, person, "friend")
        if spot:
            spots.append(spot)
    friends.sort(key=by_distance)

    others = []
    rows = db.execute("SELECT * FROM users WHERE id != ? AND id NOT IN (SELECT friend_id FROM friends WHERE user_id = ?)",
                      me["id"], me["id"])
    for row in rows:
        person = describe(me, row)
        others.append(person)
        spot = map_spot(row, person, "nearby")
        if spot:
            spots.append(spot)
    others.sort(key=by_match)

    poked_me = db.execute("SELECT id, username FROM users WHERE id IN (SELECT sender FROM pokes WHERE receiver = ?)", me["id"])

    i_poked = []
    for row in db.execute("SELECT receiver FROM pokes WHERE sender = ?", me["id"]):
        i_poked.append(row["receiver"])

    return render_template("pages/home.html", me=me, friends=friends, others=others, poked_me=poked_me, i_poked=i_poked,
                           spots=spots)


@app.route("/profile", methods=["GET", "POST"])
def profile():
    """Edit hobbies, phone number and address"""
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

        address = request.form.get("address").strip()
        lat = me["lat"]
        lng = me["lng"]

        # Only look the address up again if it changed
        if address != me["address"]:
            location = lookup(address)
            if location is None:
                lat = None
                lng = None
                if address != "":
                    flash("We couldn't find that address, so distances may be missing.")
            else:
                lat = location[0]
                lng = location[1]

        db.execute("UPDATE users SET phone = ?, address = ?, lat = ?, lng = ?, hobbies = ? WHERE id = ?",
                   request.form.get("phone").strip(), address, lat, lng, ",".join(hobbies), me["id"])
        flash("Profile saved.")
        return redirect("/home")

    return render_template("pages/profile.html", me=me, hobbies=HOBBIES, mine=me["hobbies"].split(","))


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
