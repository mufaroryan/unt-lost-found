# How the UNT Lost & Found app works

A beginner-friendly tour of the code, plus a demo script and test checklist
for testing day. Read sections 1–4 first: they explain 90% of the app.

---

## 1. The big picture

```
            you click something
                    │
                    ▼
   ┌──────────────────────────────────┐
   │ app.py  (runs top to bottom)     │
   │  1. load styling + session_state │
   │  2. which page are we on?        │
   │  3. call that screen's render()  │──► screens/home.py, browse.py, …
   │  4. draw the bottom tab bar      │
   └──────────────────────────────────┘
          │ screens use…                 
          ├──► ui.py     how things LOOK  (cards, badges, colors, tab bar)
          ├──► state.py  what we REMEMBER (logged-in user, current page)
          ├──► db.py     what we SAVE     (accounts + reports in lostfound.db)
          └──► data.py   the RULES        (validation, search, matching score)
```

The layers are kept apart on purpose:

| File | Job | Uses Streamlit? |
|---|---|---|
| `data.py` | Rules: what a report is, checking input, search, match scores | No |
| `db.py` | Saving/loading with SQLite | No |
| `state.py` | Remembering things between clicks; switching screens | Yes |
| `ui.py` | Styling and reusable pieces (item cards, badges, tab bar) | Yes |
| `screens/*.py` | One file per screen, each with a `render()` function | Yes |
| `app.py` | Starts everything and picks which screen to show | Yes |

Because `data.py` and `db.py` don't use Streamlit, we can test them with
plain Python (`python -m unittest`).

---

## 2. The one Streamlit idea you must understand: reruns

**Every time you click a button or change an input, Streamlit runs `app.py`
again from the very top.**

That has two consequences:

1. **Normal variables are forgotten** after each click. Anything we need to
   keep goes in `st.session_state`, which survives reruns:
   ```python
   st.session_state.page = "home"          # which screen to show
   st.session_state.user = {"name": "Taylor Eagle", "email": "demo@my.unt.edu"}
   ```
2. **A button "returns True" only on the run right after it's clicked:**
   ```python
   if st.button("Back to Home"):   # True only on the rerun caused by the click
       go("home")
   ```

### How we change screens
`state.go()` saves the new page name, then calls `st.rerun()`:
```python
def go(page, **values):
    for key, value in values.items():
        st.session_state[key] = value      # e.g. selected_id="UNT-10001"
    st.session_state.page = page
    st.rerun()                             # start app.py again, now on the new page
```
Then `app.py` looks up the page name in the `SCREENS` dictionary and calls the
matching `render()` function.

### Forms
Inside `with st.form(...)`, typing doesn't trigger reruns. The app only reruns
when the submit button is pressed, so nothing jumps around while you type.

---

## 3. Following one click: "Submit Report"

1. You fill in the form on **Report Lost Item** (`screens/report.py`) and
   press **✓ Submit Report**.
2. Streamlit reruns `app.py`. `session_state.page` is `"report_lost"`, so
   `report.render("Lost")` runs, and this time `submit_pressed` is `True`.
3. `validate_report()` in `data.py` checks the fields. If something's wrong,
   it returns a message, we show `st.error(...)` and stop.
4. If everything's OK, we build a `Report` object and save it:
   `db.add_report(report)` runs an SQL `INSERT` into `lostfound.db`.
5. `go("confirmation", last_report_id=report.id, message={...})` switches screens.
6. **Confirmation** (`screens/confirmation.py`) loads that report from the
   database, shows the summary, and checks `matches_for(report)` to see if
   anything already matches.

Almost every feature follows the same pattern:
**input → check with data.py → save with db.py → go() to the next screen.**

---

## 4. Where data lives

| What | Where | Lasts until… |
|---|---|---|
| Current page, logged-in user, toggles | `st.session_state` | you log out or close the tab |
| Accounts, reports, photos, "Not a match" choices | `lostfound.db` (SQLite file) | you delete the file |

### The database tables (`db.py`)
- **users**: email, name, password_hash, salt
- **reports**: id, name, kind (Lost/Found), category, description, location,
  spot, when_date, time, owner, status (Active/Resolved), photo
- **hidden_matches**: the pairs a user marked "Not a match"

**Passwords are never stored.** We store a *hash*: the password scrambled
200,000 times with a random *salt*. To check a login we scramble what was typed
the same way and compare the results. Even if someone stole the database file,
they wouldn't see anyone's password.

**Starting fresh:** stop the app, delete `lostfound.db`, start again. The first
run recreates the tables, the demo account and the sample items.

---

## 5. How matching works (`data.match_score`)

A **lost** report is compared with every **found** report (and vice versa).
Points:

| Rule | Points |
|---|---|
| Same category | 45 |
| Same building | 25 |
| Dates 0–1 days apart / 2–3 days / 4–7 days | 15 / 10 / 5 |
| Shared description words (3 each, common words like "the" ignored) | up to 15 |
| Different category | whole score cut in half |

Anything with **50 or more** counts as a possible match, so the same category
alone (45) is not enough: something else (place, date or words) must match too. Lost↔lost,
found↔found and resolved reports never match.

**Worked example (from the sample data).** Your lost "Sony WH-1000XM4
Headphones" at Willis Library:

- vs. found headphones at **Willis Library**, same day:
  45 (category) + 25 (building) + 15 (date) + 15 (shared words: sony, black,
  gray, case, headphones…) = **100 → 🟢 Strong match**
- vs. found headphones at **Sage Hall**, 1 day apart:
  45 + 0 + 15 + 15 = **75 → 🟡 Good match**

That's why the demo account opens with 2 possible matches, the same as the
Figma wireframe.

---

## 6. File-by-file tour

| File | Screen | Owner | What to look at |
|---|---|---|---|
| `screens/login.py` | 1 Login | Jakolby | `db.check_login()`; the ⚡ demo button |
| `screens/create_account.py` | 2 Create Account | Jakolby | chained checks with `or`; `db.create_user()` |
| `screens/home.py` | 3 Home | Mufaro | `@st.fragment(run_every="15s")` live header; map; chart |
| `screens/report.py` | 4 & 5 Report Lost/Found | Mufaro | one form for both, chosen by `kind` |
| `screens/browse.py` | 6 Browse/Search | Osaivbie | `data.search()` does the filtering |
| `screens/item_details.py` | 7 Item Details | Osaivbie | different buttons for owner vs. others; `@st.dialog` pop-ups |
| `screens/matches.py` | 8 Possible Matches | Raul | scores shown with `st.progress`; "This is mine!" / "Not a match" |
| `screens/my_reports.py` | 9 My Reports | Raul | tabs: All / Lost / Found / Resolved |
| `screens/confirmation.py` | 10 Confirmation | everyone | animated check; balloons |
| `screens/settings.py` | 11 Settings | everyone | toggles linked to session_state by `key=` |

### Streamlit features used (and what they do)
| Feature | Where | What it does |
|---|---|---|
| `st.session_state` | everywhere | memory that survives reruns |
| `st.form` | login, sign-up, report | only reruns when submitted |
| `st.dialog` | item details, matches | pop-up "Are you sure?" windows |
| `st.fragment(run_every=…)` | home header | refreshes one part of the page by itself |
| `st.toast` | home, matches | small pop-up notice in the corner |
| `st.balloons` | confirmation | celebration animation |
| `st.map`, `st.bar_chart` | home | campus map and category chart |
| `st.container(key="tabbar")` | ui.py | gives the tab bar a CSS class so CSS can pin it to the bottom |
| `st.markdown(..., unsafe_allow_html=True)` | ui.py, screens | custom HTML for cards and the header |

**Security note:** whenever user-typed text goes into HTML we wrap it in
`escape()`. Otherwise someone could type HTML code into a report and break
the page.

---

## 7. Changing common things

| I want to… | Change this |
|---|---|
| Add a category | `CATEGORIES` and `CATEGORY_ICONS` in `data.py` |
| Add a building / fix a map pin | `CAMPUS_LOCATIONS` in `data.py` (latitude, longitude) |
| Make matching stricter or looser | `MATCH_THRESHOLD` (50) or the points in `match_score()` |
| Change colors | color constants at the top of `ui.py` and `.streamlit/config.toml` |
| Change the tab bar | `TABS` in `ui.py` |
| Add a new screen | make `screens/new.py` with `render()`, import it in `app.py`, add it to `SCREENS` |
| Change the demo login | `DEMO_EMAIL` / `DEMO_PASSWORD` in `db.py`, then delete `lostfound.db` |

---

## 8. Demo script for testing day (about 5 minutes)

**Before you start:** delete `lostfound.db` so the data is clean, then run
`streamlit run app.py`. Make the browser window narrow, or open the phone
view (F12 → device toolbar), so it looks like a phone app.

1. **Login.** Type `eagle@gmail.com` and press Log In: an error asks for a UNT
   email *(validation)*. Then press **⚡ Try the demo account**.
2. **Home.** Point out the live header numbers (2 matches), the campus map
   (red = lost, blue = found) and the "By category" chart.
3. **Possible Matches.** Tap the "You have 2 possible matches" button. Show
   the scores (100% strong, 75% good) and explain the points from section 5.
   Press **Not a match** on the 75% one: it disappears and a pop-up confirms it.
4. **Confirm a match.** Press **✓ This is mine!** on the 100% match, then **Yes**
   in the pop-up: balloons, and both reports are now Resolved.
5. **Report an item.** Go to **➕ Report**, switch to **Found**, and report
   "Gray backpack" (category: Clothing & Accessories) at Willis Library with a
   photo. Confirmation shows the report ID.
6. **Browse.** Search "backpack": your new item shows with its photo. Try the
   Lost/Found filter.
7. **My Reports.** Show the tabs and the Active/Resolved labels.
8. **Two users live (optional, impressive).** Leave the first window on
   **Home**. Open a second browser window (incognito), create a new account, and
   report a *lost* "Gray backpack" (Clothing & Accessories) at Willis Library.
   Within about 15 seconds the first window pops up "New possible match!" and
   the Matches number goes up.
9. **Settings.** Profile card, notification toggles, Log Out.

---

## 9. Test checklist

Automated: run `python -m unittest`. All 14 tests should pass. They cover
validation, the matching rules, search, accounts (sign up, login, wrong
password, duplicate email) and saving/resolving/deleting reports.

Manual test cases:

| # | Steps | Expected |
|---|---|---|
| 1 | Log in with a non-UNT email | Error: "Use your @unt.edu…" |
| 2 | Log in with the wrong password | Error: "Wrong email or password." |
| 3 | Create an account with mismatched passwords | Error: "Passwords do not match." |
| 4 | Create an account with an email that already exists | Error: "already exists" |
| 5 | Password under 8 characters | Error shown |
| 6 | Submit a report with no name or no description | Error shown, nothing saved |
| 7 | Choose "Other / off-campus" without a specific spot | Error asks for the spot |
| 8 | Submit a valid report with a photo | Confirmation with an ID; photo shows on the card |
| 9 | Upload a photo over 5 MB | Error: photo too big |
| 10 | Search a word that matches nothing | "No items match your search" |
| 11 | Report lost "Honda Car Keys", category Keys & ID, at Highland Street Garage | The sample found keys appear in Possible Matches |
| 12 | Press "Not a match" | That suggestion disappears and stays gone after logging out and back in |
| 13 | Press "This is mine!" → Yes | Both reports become Resolved; balloons |
| 14 | Mark your own report resolved | Moves to the Resolved tab |
| 15 | Delete your own report | Gone from My Reports and Browse |
| 16 | Open someone else's report | No resolve/delete buttons; claim instructions instead |
| 17 | Close the browser, reopen, log in | Reports are still there (saved in the database) |
| 18 | Log out | Back to Login; the tab bar is gone |

---

## 10. Questions you might be asked

**Why Streamlit?** It lets us build a web UI in pure Python, which the team
agreed on, and it handles the browser side for us.

**Where is data stored?** In SQLite (`lostfound.db`), a database that lives in
one file and comes built into Python.

**How are passwords protected?** They're hashed with PBKDF2-SHA256 and a random
salt per user. The real password is never saved.

**How does matching work?** A 0–100 points score (section 5). It's simple and
explainable on purpose. A future version could use image recognition.

**How do you know it works?** 14 automated unit tests plus the manual
checklist above.

**What would you add next?** Email verification through UNT login, messaging
between students, reminders before a report expires, and moving the database to
a hosted service so data survives redeploys.

---

## 11. Troubleshooting

| Problem | Fix |
|---|---|
| `streamlit` not recognized | Activate the virtual environment first (`source .venv/bin/activate`, or `.venv\Scripts\activate` on Windows) |
| `ModuleNotFoundError: lostfound` | Run the command from inside the `unt-lost-found` folder |
| Weird or old data | Stop the app, delete `lostfound.db`, start again |
| Changed code but nothing changed | Press **R** in the browser, or choose "Always rerun" when Streamlit asks |
| Tab bar shows at the bottom of the page instead of stuck to the screen | Update Streamlit: `pip install -U streamlit` |
| Port already in use | `streamlit run app.py --server.port 8502` |
