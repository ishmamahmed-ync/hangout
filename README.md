# Hangout

A simple website for finding friends nearby who share your hobbies.

- Log in or create an account
- Pick 5 of 20 hobbies, and add your phone number and address
- The home page lists your friends with how many minutes away they are, how many hobbies you share, and Message and Poke buttons
- See who poked you and poke them back
- Find people nearby with similar hobbies and add or message them
- Addresses are never shown to anyone, only "X min away"

Built with HTML, CSS, JavaScript, Flask, Jinja and SQLite.

## Run it

```
python3 -m venv ~/flaskenv
source ~/flaskenv/bin/activate
pip install flask
flask run --port 8000
```

Then open http://127.0.0.1:8000.

`users.db` comes with 15 sample profiles in Cambridge and Allston. Log in as `ishmam` with the password `password`. Ishmam's friends are ali, vicente, aino, aaron, bidisha, kate, rita and kanad, and jordan, mei, diego, zara, felix and hana are other people nearby. Every sample account uses the password `password`. Delete `users.db` to reset it; it is rebuilt with the samples on the next start.

## Files

```
app.py              routes and database code
users.db            SQLite database
static/styles.css
templates/
    index.html      log in page
    layout.html     shared header and the hobby-limit script
    pages/          register, profile, home, chat
```
