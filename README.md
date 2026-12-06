# Hangout

A simple website for finding friends nearby who share your hobbies.

- Log in or create an account
- Pick 5 of 20 hobbies, and add your phone number and ZIP code
- The home page has a map on the left and your lists on the right
- The lists show your friends with their ZIP code, roughly how many minutes away they are, how many hobbies you share, and Message and Poke buttons
- See who poked you and poke them back
- Find people nearby with similar hobbies and add or message them
- All your conversations are kept in one Messages page
- Every profile has a square placeholder for a photo
- Nobody is ever asked for an address. Other people can see your ZIP code and nothing else about where you live

Built with HTML, CSS, JavaScript, Python, Flask, Jinja and SQLite, using the CS50 Library.

## Run it

```
python3 -m venv ~/flaskenv
source ~/flaskenv/bin/activate
pip install -r requirements.txt
flask run --port 8000
```

Then open http://127.0.0.1:8000.

`users.db` comes with 15 sample profiles in Cambridge and Allston. Log in as `ishmam` with the password `password`. Ishmam's friends are ali, vicente, aino, aaron, bidisha, kate, rita and kanad, and jordan, mei, diego, zara, felix and hana are other people nearby. Every sample account uses the password `password`.

To reset the database to just the samples, run `python seed.py`. This deletes all other accounts, friends, pokes and messages.

## How distance and the map work

People pick their ZIP code from a list in `app.py` (`ZIPS`), which stores the middle of each ZIP code area. `minutes_away` works out the straight-line distance between the middles of two people's ZIP codes and turns it into walking minutes at 5 km/h. People in the same ZIP code are shown as "same ZIP code as you".

The map uses Leaflet with OpenStreetMap's free map tiles (no API key needed), turned light grey with CSS. Each ZIP code gets one green circle for your friends there and one yellow circle for people you don't know yet. Hover over a circle to see who is in it.

## Files

```
app.py              routes and helper functions
seed.py             creates users.db with the sample profiles
requirements.txt    Python libraries to install
users.db            SQLite database
static/styles.css
templates/
    index.html      log in page
    layout.html     shared header and the hobby-limit script
    pages/          register, profile, home, messages
```
