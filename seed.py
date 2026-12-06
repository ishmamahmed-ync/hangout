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
    zip TEXT NOT NULL DEFAULT '',
    hobbies TEXT NOT NULL DEFAULT ''
)""")
db.execute("CREATE TABLE friends (user_id INTEGER, friend_id INTEGER, UNIQUE(user_id, friend_id))")
db.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY, sender INTEGER, receiver INTEGER, body TEXT)")
db.execute("CREATE TABLE pokes (sender INTEGER, receiver INTEGER)")

SAMPLES = [
    {"username": "ishmam",  "phone": "617-555-0100", "zip": "02138", "hobbies": "Reading,Photography,Coffee,Travel,Movies"},

    # Ishmam's friends
    {"username": "ali",     "phone": "617-555-0101", "zip": "02138", "hobbies": "Coffee,Gaming,Movies,Running,Music"},
    {"username": "vicente", "phone": "617-555-0102", "zip": "02134", "hobbies": "Travel,Cycling,Photography,Cooking,Music"},
    {"username": "aino",    "phone": "617-555-0103", "zip": "02134", "hobbies": "Reading,Hiking,Photography,Yoga,Writing"},
    {"username": "aaron",   "phone": "617-555-0104", "zip": "02138", "hobbies": "Chess,Board Games,Movies,Tennis,Gaming"},
    {"username": "bidisha", "phone": "617-555-0105", "zip": "02142", "hobbies": "Reading,Painting,Coffee,Dancing,Travel"},
    {"username": "kate",    "phone": "617-555-0106", "zip": "02163", "hobbies": "Swimming,Running,Coffee,Hiking,Movies"},
    {"username": "rita",    "phone": "617-555-0107", "zip": "02138", "hobbies": "Cooking,Gardening,Photography,Music,Dancing"},
    {"username": "kanad",   "phone": "617-555-0108", "zip": "02134", "hobbies": "Chess,Reading,Travel,Writing,Cycling"},

    # Other people nearby
    {"username": "jordan",  "phone": "617-555-0109", "zip": "02134", "hobbies": "Movies,Coffee,Photography,Board Games,Tennis"},
    {"username": "mei",     "phone": "617-555-0110", "zip": "02135", "hobbies": "Yoga,Painting,Gardening,Reading,Coffee"},
    {"username": "diego",   "phone": "617-555-0111", "zip": "02139", "hobbies": "Running,Cycling,Gaming,Music,Travel"},
    {"username": "zara",    "phone": "617-555-0112", "zip": "02138", "hobbies": "Writing,Reading,Movies,Dancing,Photography"},
    {"username": "felix",   "phone": "617-555-0113", "zip": "02134", "hobbies": "Tennis,Swimming,Hiking,Chess,Cooking"},
    {"username": "hana",    "phone": "617-555-0114", "zip": "02140", "hobbies": "Coffee,Travel,Painting,Board Games,Yoga"},
]

# Every sample account uses the password "password"
for person in SAMPLES:
    db.execute("INSERT INTO users (username, password, phone, zip, hobbies) VALUES (?, ?, ?, ?, ?)",
               person["username"], generate_password_hash("password"), person["phone"],
               person["zip"], person["hobbies"])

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
