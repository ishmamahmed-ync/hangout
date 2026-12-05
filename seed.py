# Run "python seed.py" to create a fresh users.db with the sample profiles.
# Warning: this deletes everything already in users.db.

from cs50 import SQL
from werkzeug.security import generate_password_hash

# Start with an empty database file
open("users.db", "w").close()
db = SQL("sqlite:///users.db")

db.execute("""CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    phone TEXT NOT NULL DEFAULT '',
    address TEXT NOT NULL DEFAULT '',
    lat REAL,
    lng REAL,
    hobbies TEXT NOT NULL DEFAULT ''
)""")
db.execute("CREATE TABLE friends (user_id INTEGER, friend_id INTEGER, UNIQUE(user_id, friend_id))")
db.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY, sender INTEGER, receiver INTEGER, body TEXT)")
db.execute("CREATE TABLE pokes (sender INTEGER, receiver INTEGER)")

SAMPLES = [
    {"username": "ishmam",  "phone": "617-555-0100", "address": "Harvard Yard, Cambridge",           "lat": 42.3744, "lng": -71.1169, "hobbies": "Reading,Photography,Coffee,Travel,Movies"},

    # Ishmam's friends
    {"username": "ali",     "phone": "617-555-0101", "address": "Harvard Square, Cambridge",         "lat": 42.3736, "lng": -71.1190, "hobbies": "Coffee,Gaming,Movies,Running,Music"},
    {"username": "vicente", "phone": "617-555-0102", "address": "Central Square, Cambridge",         "lat": 42.3653, "lng": -71.1037, "hobbies": "Travel,Cycling,Photography,Cooking,Music"},
    {"username": "aino",    "phone": "617-555-0103", "address": "Inman Square, Cambridge",           "lat": 42.3741, "lng": -71.1010, "hobbies": "Reading,Hiking,Photography,Yoga,Writing"},
    {"username": "aaron",   "phone": "617-555-0104", "address": "Porter Square, Cambridge",          "lat": 42.3884, "lng": -71.1191, "hobbies": "Chess,Board Games,Movies,Tennis,Gaming"},
    {"username": "bidisha", "phone": "617-555-0105", "address": "Kendall Square, Cambridge",         "lat": 42.3625, "lng": -71.0862, "hobbies": "Reading,Painting,Coffee,Dancing,Travel"},
    {"username": "kate",    "phone": "617-555-0106", "address": "Barry's Corner, Allston",           "lat": 42.3640, "lng": -71.1300, "hobbies": "Swimming,Running,Coffee,Hiking,Movies"},
    {"username": "rita",    "phone": "617-555-0107", "address": "Harvard Ave, Allston",              "lat": 42.3530, "lng": -71.1320, "hobbies": "Cooking,Gardening,Photography,Music,Dancing"},
    {"username": "kanad",   "phone": "617-555-0108", "address": "Harvard Business School, Allston",  "lat": 42.3655, "lng": -71.1220, "hobbies": "Chess,Reading,Travel,Writing,Cycling"},

    # Other people nearby
    {"username": "jordan",  "phone": "617-555-0109", "address": "Packard's Corner, Allston",         "lat": 42.3519, "lng": -71.1250, "hobbies": "Movies,Coffee,Photography,Board Games,Tennis"},
    {"username": "mei",     "phone": "617-555-0110", "address": "Union Square, Allston",             "lat": 42.3530, "lng": -71.1370, "hobbies": "Yoga,Painting,Gardening,Reading,Coffee"},
    {"username": "diego",   "phone": "617-555-0111", "address": "Mass Ave & Prospect St, Cambridge", "lat": 42.3667, "lng": -71.1060, "hobbies": "Running,Cycling,Gaming,Music,Travel"},
    {"username": "zara",    "phone": "617-555-0112", "address": "Mount Auburn St, Cambridge",        "lat": 42.3725, "lng": -71.1220, "hobbies": "Writing,Reading,Movies,Dancing,Photography"},
    {"username": "felix",   "phone": "617-555-0113", "address": "Western Ave, Allston",              "lat": 42.3625, "lng": -71.1340, "hobbies": "Tennis,Swimming,Hiking,Chess,Cooking"},
    {"username": "hana",    "phone": "617-555-0114", "address": "Kirkland St, Cambridge",            "lat": 42.3770, "lng": -71.1120, "hobbies": "Coffee,Travel,Painting,Board Games,Yoga"},
]

# Every sample account uses the password "password"
for person in SAMPLES:
    db.execute("INSERT INTO users (username, password, phone, address, lat, lng, hobbies) VALUES (?, ?, ?, ?, ?, ?, ?)",
               person["username"], generate_password_hash("password"), person["phone"],
               person["address"], person["lat"], person["lng"], person["hobbies"])

# Make Ishmam friends with his 8 friends
ishmam = db.execute("SELECT id FROM users WHERE username = 'ishmam'")[0]["id"]
for name in ["ali", "vicente", "aino", "aaron", "bidisha", "kate", "rita", "kanad"]:
    friend = db.execute("SELECT id FROM users WHERE username = ?", name)[0]["id"]
    db.execute("INSERT INTO friends (user_id, friend_id) VALUES (?, ?)", ishmam, friend)
    db.execute("INSERT INTO friends (user_id, friend_id) VALUES (?, ?)", friend, ishmam)

# Kate has poked Ishmam, so the poke feature shows up straight away
kate = db.execute("SELECT id FROM users WHERE username = 'kate'")[0]["id"]
db.execute("INSERT INTO pokes (sender, receiver) VALUES (?, ?)", kate, ishmam)

print("Created users.db with", len(SAMPLES), "sample profiles.")
