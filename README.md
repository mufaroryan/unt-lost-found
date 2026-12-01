# UNT Lost & Found

CSCE 3444 · Team "Find my" · A Python (Streamlit) version of our Figma design.
All 11 screens, with saved accounts and reports, photo uploads, a campus map,
match scores, pop-ups and a phone-style tab bar.

👉 **New to the code? Read [HOW_IT_WORKS.md](HOW_IT_WORKS.md).** It explains
everything, and includes a demo script and a test checklist.

## Run it

Needs Python 3.10 or newer.

```sh
cd unt-lost-found
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Open http://localhost:8501, then press **⚡ Try the demo account**
(demo@my.unt.edu / eagle2026), or create your own account with any
`@unt.edu` / `@my.unt.edu` email.

Run the tests: `python -m unittest`

## Files

```
app.py                     starts the app, picks the screen, draws the tab bar
lostfound/
  data.py                  rules: Report, validation, search, match scores (no Streamlit)
  db.py                    SQLite database: accounts, reports, hidden matches
  state.py                 session memory + go(page) to switch screens
  ui.py                    styling, item cards, badges, tab bar
  screens/
    login.py               1  Login                 — Jakolby King
    create_account.py      2  Create Account        — Jakolby King
    home.py                3  Home                  — Mufaro
    report.py              4/5 Report Lost / Found  — Mufaro
    browse.py              6  Browse / Search       — Osaivbie Obaje
    item_details.py        7  Item Details          — Osaivbie Obaje
    matches.py             8  Possible Matches      — Raul Karki
    my_reports.py          9  My Reports            — Raul Karki
    confirmation.py        10 Confirmation          — everyone
    settings.py            11 Settings              — everyone
tests/test_data.py         14 automated tests
.streamlit/config.toml     UNT green theme
```

`lostfound.db` is created automatically on the first run. Delete it to reset
to the sample data.

## Deploy (optional)

Push to GitHub, then at share.streamlit.io choose this repo with `app.py` as the
main file. Note: the free hosting resets the database whenever the app restarts.
That's fine for a class demo, but not for real use.

Not an official UNT service. Sample listings are fictional.
