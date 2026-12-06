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
    {"username": "ali",     "phone": "617-555-0101", "address": "Dane Hall, Cambridge",               "lat": 42.3780, "lng": -71.1195, "hobbies": "Coffee,Gaming,Movies,Running,Music"},
    {"username": "vicente", "phone": "617-555-0102", "address": "100 South Campus Drive, Allston",   "lat": 42.3635, "lng": -71.1255, "hobbies": "Travel,Cycling,Photography,Cooking,Music"},
    {"username": "aino",    "phone": "617-555-0103", "address": "100 South Campus Drive, Allston",   "lat": 42.3635, "lng": -71.1255, "hobbies": "Reading,Hiking,Photography,Yoga,Writing"},
    {"username": "aaron",   "phone": "617-555-0104", "address": "Dane Hall, Cambridge",               "lat": 42.3780, "lng": -71.1195, "hobbies": "Chess,Board Games,Movies,Tennis,Gaming"},
    {"username": "bidisha", "phone": "617-555-0105", "address": "Kendall Square, Cambridge",         "lat": 42.3625, "lng": -71.0862, "hobbies": "Reading,Painting,Coffee,Dancing,Travel"},
    {"username": "kate",    "phone": "617-555-0106", "address": "Soldiers Field Park, Allston",       "lat": 42.3667, "lng": -71.1230, "hobbies": "Swimming,Running,Coffee,Hiking,Movies"},
    {"username": "rita",    "phone": "617-555-0107", "address": "Peabody Terrace, Cambridge",         "lat": 42.3658, "lng": -71.1135, "hobbies": "Cooking,Gardening,Photography,Music,Dancing"},
    {"username": "kanad",   "phone": "617-555-0108", "address": "25 Lincoln Street, Allston",         "lat": 42.3575, "lng": -71.1385, "hobbies": "Chess,Reading,Travel,Writing,Cycling"},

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

# A few sample messages so the inbox isn't empty
def ids(name):
    return db.execute("SELECT id FROM users WHERE username = ?", name)[0]["id"]

SAMPLE_MESSAGES = [
    ["aino", "ishmam", "Photo walk along the Charles on Saturday?"],
    ["ishmam", "aino", "I'm in! Morning works best for the light."],
    ["kanad", "ishmam", "Did you finish the reading for Thursday?"],
    ["ali", "ishmam", "Coffee after class?"],
    ["ishmam", "ali", "Yes! 3pm at the usual place?"],
]
for message in SAMPLE_MESSAGES:
    db.execute("INSERT INTO messages (sender, receiver, body) VALUES (?, ?, ?)", ids(message[0]), ids(message[1]), message[2])

# Kate has poked Ishmam, so the poke feature shows up straight away
kate = db.execute("SELECT id FROM users WHERE username = 'kate'")[0]["id"]
db.execute("INSERT INTO pokes (sender, receiver) VALUES (?, ?)", kate, ishmam)

print("Created users.db with", len(SAMPLES), "sample profiles.")
