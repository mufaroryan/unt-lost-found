# UNT Lost & Found

**A campus app that reconnects University of North Texas students with their lost belongings.**

Students report items they've lost or found, drop a pin where it happened, and the
app automatically suggests likely matches between lost and found reports.

> CSCE 3444 — University of North Texas · Fall 2026
> Team **"Find my"** (Group 5)

---

## Table of contents

- [Features](#features)
- [Screens](#screens)
- [Tech stack](#tech-stack)
- [Getting started](#getting-started)
- [Using the app](#using-the-app)
- [Project structure](#project-structure)
- [How matching works](#how-matching-works)
- [Testing](#testing)
- [Changes from usability testing](#changes-from-usability-testing)
- [Design and development process](#design-and-development-process)
- [Team](#team)
- [Limitations and future work](#limitations-and-future-work)
- [Acknowledgments](#acknowledgments)

---

## Features

- **UNT accounts.** Sign up and log in with an `@unt.edu` or `@my.unt.edu` email.
  Passwords are hashed (PBKDF2-SHA256 with a per-user salt) and never stored as text.
- **Report lost or found items.** Name, category, description, building, date, time and
  an optional photo.
- **Exact map pins.** Tap a campus map to mark exactly where an item was lost or found.
  The nearest building is selected for you.
- **Automatic matching.** Every lost report is scored against every found report (0–100)
  using category, distance, date and shared description words.
- **Browse and search.** Keyword search with Lost/Found and category filters.
- **Campus map.** Every active report on one map (red = lost, blue = found), with a
  building-by-building list.
- **Live updates.** The Home screen refreshes itself and pops up a notice when a new
  match appears.
- **Verified claims.** Finders record a private detail only the owner would know. "This is
  mine!" opens a claim that Lost & Found staff check before approving, and pickup requires a
  UNT ID. Clear pickup steps and office hours are shown throughout.
- **Staff admin dashboard.** A staff role can review claims side by side with the private
  detail, handle reported posts, and search, resolve or remove any post.
- **Report this post.** Students can flag fake, offensive or private-information posts for
  staff review.
- **Automatic expiry.** Unresolved reports are hidden after 60 days.
- **Accessibility options.** Larger-text and high-contrast modes, photo descriptions for
  screen readers, statuses written in words (never color alone), keyboard navigation.
- **Saved data.** Everything is stored in a SQLite database, so reports survive closing
  the browser, and multiple users see each other's reports.
- **Mobile-first design.** Phone-width layout, a bottom tab bar and UNT green branding,
  based on our Figma wireframes.

## Screens

| # | Screen | What it does |
|---|---|---|
| 1 | Login | Email and password login, plus a one-click demo account |
| 2 | Create Account | Sign-up with UNT email validation |
| 3 | Home | Live stats, quick actions, recent items, map and category chart |
| 4 | Report Lost Item | Report form with pin map and photo upload |
| 5 | Report Found Item | Same form, worded for found items |
| 6 | Browse / Search | Search and filter all active reports |
| 7 | Item Details | Full report, its location on a map, and owner actions |
| 8 | Possible Matches | Ranked matches with scores, distances and a map |
| 9 | My Reports | Your reports, in All / Lost / Found / Resolved tabs |
| 10 | Confirmation | Summary after submitting, resolving or matching |
| 11 | Settings | Profile, notification toggles, log out |
| 12 | Campus Map | All active reports on one map, by building |
| 13 | Admin Dashboard | Staff only: review claims, reported posts and all posts |

<!-- Add screenshots here, e.g. ![Home screen](docs/screenshots/home.png) -->

## Tech stack

| Part | Technology |
|---|---|
| Language | Python 3.9+ |
| Web UI | [Streamlit](https://streamlit.io) |
| Database | SQLite (built into Python) |
| Maps | Streamlit maps + [streamlit-folium](https://github.com/randyzwitch/streamlit-folium) for tap-to-pin |
| Map data | Building coordinates from [OpenStreetMap](https://www.openstreetmap.org) |
| Tests | Python `unittest` |
| Design | Figma, Figma Make |

## Getting started

### Requirements
- Python **3.9 or newer** (3.11+ recommended)
- Git

### Install

```bash
git clone https://github.com/mufaroryan/unt-lost-found.git
cd unt-lost-found

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### Run

```bash
streamlit run app.py
```

The app opens at **http://localhost:8501**.

On the first run the app creates `lostfound.db` with sample reports and a demo account.
To reset all data, stop the app, delete `lostfound.db` and start it again.

> If `streamlit-folium` fails to install, the app still runs. The report screen just
> uses the selected building instead of an exact pin.

## Using the app

**Quick demo:** on the login screen, press **⚡ Try the demo account** (student) or
**🛡️ Staff demo account** (Lost & Found staff).

| Account | Email | Password |
|---|---|---|
| Student | `demo@my.unt.edu` | `eagle2026` |
| Staff (admin) | `staff@unt.edu` | `staff2026` |

Or create your own account with any `@unt.edu` / `@my.unt.edu` email. Please don't use
your real UNT password, since this is a class project.

End-to-end scenario:
1. As the student, open **Possible Matches** for the lost headphones (scores 100% and 75%).
2. Press **🙋 This is mine!** and describe a detail only the owner knows, for example
   "my initials T.E. are written inside the case". The claim goes to staff.
3. Log in as **staff**. The **Admin** tab shows the claim beside the finder's private
   detail ("Initials T.E. written inside the case"). Approve it.
4. Back as the student, **My Reports → My claims** shows "Approved" with pickup steps.

Also try: report a found item (a private detail is required), report a post with
🚩, and switch on **Larger text** or **High contrast** in Profile → Accessibility.

## Project structure

```
unt-lost-found/
├── app.py                    # Entry point: picks the screen and draws the tab bar
├── requirements.txt
├── lostfound/
│   ├── data.py               # Report model, validation, search, distances, match scores
│   ├── db.py                 # SQLite: accounts, reports, claims, flags, hidden matches
│   ├── state.py              # Session memory and go(page) navigation
│   ├── ui.py                 # Styling, item cards, badges, maps, tab bar
│   ├── pin_map.py            # Tap-the-map pin picker (streamlit-folium)
│   ├── dialogs.py            # Pop-ups: claim an item, report a post
│   └── screens/              # One file per screen, each with a render() function
│       ├── login.py
│       ├── create_account.py
│       ├── home.py
│       ├── report.py         # Report Lost and Report Found
│       ├── browse.py
│       ├── item_details.py
│       ├── matches.py
│       ├── my_reports.py
│       ├── confirmation.py
│       ├── settings.py
│       ├── campus_map.py
│       └── admin.py          # Staff dashboard
└── tests/
    └── test_data.py          # 31 automated tests
```

### How the code fits together

- **Streamlit reruns `app.py` on every click.** Anything that must survive between clicks
  (the current screen, the logged-in user, a dropped pin) is kept in `st.session_state`.
- **Navigation:** `state.go("page_name")` saves the next screen and reruns the app.
  `app.py` then calls that screen's `render()` function.
- **Most actions follow the same flow:** input → checked by `data.py` → saved by `db.py`
  → `go()` to the next screen.
- **Separation of concerns:** `data.py` and `db.py` contain no Streamlit code, so all
  business rules can be tested with plain Python.
- **Security:** passwords are hashed and salted, SQL queries use `?` placeholders to
  prevent SQL injection, and user-typed text is escaped before it's shown as HTML.
- **Roles:** every account has a role. Sign-up always creates `student` accounts; only the
  app itself creates the `admin` (staff) account, so nobody can make themselves an admin.
- **Claims:** a claim is stored separately and changes nothing until staff approve it; then
  both the found report and the claimer's lost report close.

## How matching works

`data.match_score()` compares a lost report with a found report:

| Rule | Points |
|---|---|
| Same category | 45 |
| Both have exact pins: within 50 m / 150 m / 300 m | 25 / 15 / 8 |
| Otherwise, same building | 25 |
| Dates 0–1 / 2–3 / 4–7 days apart | 15 / 10 / 5 |
| Shared description words (3 each, common words ignored) | up to 15 |
| Different categories | total halved |

A score of **50 or more** is shown as a possible match. Lost reports only match found
reports, and resolved reports never match. Distances use the haversine formula.

## Testing

```bash
python -m unittest
```

The 31 automated tests cover validation, every matching rule, distances and pins,
search, sign-up and login (including wrong passwords and duplicate emails), roles,
claims and staff decisions, reported posts, expiry, saving, resolving and deleting
reports, and upgrading an older database. They use a temporary
database, so your data is never touched.

### Manual test cases

| # | Steps | Expected result |
|---|---|---|
| 1 | Log in with a non-UNT email | Error asks for an @unt.edu email |
| 2 | Log in with the wrong password | "Wrong email or password." |
| 3 | Sign up with mismatched passwords | "Passwords do not match." |
| 4 | Sign up with an email that already exists | "Already exists" error |
| 5 | Submit a report with no name or description | Error shown, nothing saved |
| 6 | Submit a valid report with a photo and pin | Confirmation with a report ID; photo and pin shown |
| 7 | Upload a photo over 5 MB | "Photo is too big" error |
| 8 | Search for a word that matches nothing | "No items match your search" |
| 9 | Report a lost item matching a found one | It appears in Possible Matches with a score |
| 10 | Press "Not a match" | That suggestion stays hidden, even after logging back in |
| 11 | Press "This is mine!" and confirm | Both reports become Resolved |
| 12 | Mark your own report resolved / delete it | Moves to Resolved / removed everywhere |
| 13 | Open someone else's report | No resolve or delete buttons; claim instructions shown |
| 14 | Close the browser, reopen and log in | Reports are still there |
| 15 | Report a found item without a private detail | Error asks for one |
| 16 | Press "This is mine!" and send a claim | Claim shows as Pending; reports stay open |
| 17 | Staff approve the claim | Both reports close; claimer sees "Approved" + pickup steps |
| 18 | Report a post, then staff remove it | Post disappears for students |
| 19 | Open the Admin screen as a student | "Staff only" message |
| 20 | Turn on Larger text / High contrast | Text grows / contrast increases on every screen |

## Changes from usability testing

Group 4 tested the app on December 1, 2026. Their feedback (paraphrased) led to these changes:

| What testers raised | What we changed |
|---|---|
| Anyone could claim an item that isn't theirs | Private detail on found items, staff-approved claims, UNT ID at pickup |
| Is there admin access? | Staff role and Admin Dashboard |
| What are the steps to get my item? | Pickup steps and office hours after claiming and in My claims |
| Who handles fake or inappropriate posts? | 🚩 Report this post, staff review, 60-day expiry |
| Are there accessibility features? | Larger text, high contrast, photo descriptions, text-based statuses |
| Our app looked less polished than other teams' | Green header on every screen, Inter font, softer cards |

## Design and development process

1. **Plan:** proposal, Software Requirements Specification (SRS), UML diagrams, Trello board
2. **Design:** Figma wireframes for all screens in UNT colors
3. **Prototype:** interactive prototype in Figma Make
4. **Build:** Python + Streamlit, one screen file per team member, with shared modules
   for styling, data and the database
5. **Test and refine:** unit tests, end-to-end checks of every screen, usability testing

## Team

| Member | Contributions |
|---|---|
| **Mufaro** | Group expectations, concept, UI design and screenshots, UML; Home, Report Lost/Found and Campus Map screens |
| **Raul Karki** | Proposal, SRS, UML; Possible Matches and My Reports screens |
| **Osaivbie Obaje** | Concept, Trello; Browse/Search and Item Details screens |
| **Jakolby King** | Login and Create Account screens |
| **Everyone** | Confirmation and Settings screens, testing |

## Limitations and future work

This is a class prototype. Before a real campus launch it would need:

- **UNT single sign-on** (EUID) instead of separate passwords
- **In-app messaging** that keeps contact details private
- **Screen-reader testing** with VoiceOver and NVDA, and a full WCAG 2.1 AA audit
- **Email or push notifications** when the app is closed
- **Photo-based matching** using image similarity
- **A hosted database and photo storage.** Free Streamlit hosting resets local files
  on restart.
- **Accessibility and security reviews** before release

## Acknowledgments

- Building coordinates © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)
- AI assistance (Claude) was used during implementation, testing and documentation, as
  encouraged by our instructor. All design decisions were made and reviewed by the team.
- Built for CSCE 3444, University of North Texas.
