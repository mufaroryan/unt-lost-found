"""
data.py — the "brain" of the app.

This file holds:
  1. The Report class (what one lost/found report looks like)
  2. Lists used by the forms (categories, campus buildings)
  3. Sample reports so the app isn't empty the first time it runs
  4. Validation (checking that form input is OK)
  5. Search and the matching score

There is NO Streamlit code in here on purpose. That means we can test every
function with plain Python (see tests/test_data.py) without opening the app.
"""

from __future__ import annotations  # lets us write types like "str | None"

import math
import random
import re
from dataclasses import dataclass
from datetime import date, timedelta


# ─────────────────────────────────────────────────────────────────────────────
# 1. Lists used by the forms
# ─────────────────────────────────────────────────────────────────────────────

CATEGORIES = [
    "Electronics",
    "Headphones & Earbuds",
    "Clothing & Accessories",
    "Books & School Supplies",
    "Keys & ID",
    "Wallet & Purse",
    "Jewelry & Watch",
    "Sporting Equipment",
    "Other",
]

# An emoji for each category. Used as the picture when an item has no photo.
CATEGORY_ICONS = {
    "Electronics": "📱",
    "Headphones & Earbuds": "🎧",
    "Clothing & Accessories": "🧥",
    "Books & School Supplies": "📚",
    "Keys & ID": "🔑",
    "Wallet & Purse": "👛",
    "Jewelry & Watch": "⌚",
    "Sporting Equipment": "🏀",
    "Other": "📦",
}

# Campus buildings and their map position (latitude, longitude): the center
# of each building's outline in OpenStreetMap (checked November 2026).
# Willis Library and the University Union also match UNT Digital Library
# photo coordinates to within a few meters.
CAMPUS_LOCATIONS = {
    "Willis Library": (33.21014, -97.14901),
    "University Union": (33.21065, -97.14743),
    "Sage Hall": (33.21209, -97.14674),
    "Wooten Hall": (33.20983, -97.14567),
    "Chestnut Hall": (33.21224, -97.15255),
    "Science Research Building": (33.21409, -97.14894),
    "Pohl Recreation Center": (33.21207, -97.15426),
    "Kerr Hall": (33.20771, -97.14754),
    "Highland Street Garage": (33.20888, -97.14576),
    "Discovery Park": (33.25394, -97.15290),
}
OTHER_LOCATION = "Other / off-campus"
LOCATIONS = list(CAMPUS_LOCATIONS) + [OTHER_LOCATION]

UNT_EMAIL_ENDINGS = ("@unt.edu", "@my.unt.edu")

# Where people collect items. Taken from our Figma design: confirm with UNT
# before a real launch.
LOST_AND_FOUND_OFFICE = "University Union, Room 368"
OFFICE_HOURS = "Monday–Friday, 8 AM–5 PM"
PICKUP_STEPS = [
    f"Go to the UNT Lost & Found office: {LOST_AND_FOUND_OFFICE} ({OFFICE_HOURS}).",
    "Bring your UNT student ID. Staff check it against the name on your claim.",
    "Give staff your claim number. They hand over the item and close both reports.",
]

# Reports nobody has resolved are hidden after this many days.
EXPIRY_DAYS = 60

# Why someone might report a post (Report this post button).
FLAG_REASONS = [
    "Fake or spam report",
    "Offensive or inappropriate",
    "Shows private information (ID, card number…)",
    "Duplicate report",
    "Something else",
]


# ─────────────────────────────────────────────────────────────────────────────
# 2. The Report class
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Report:
    """One lost or found report.

    @dataclass writes the boring __init__ method for us, so we can create a
    report like:  Report(id="UNT-1", name="Keys", kind="Lost", ...)
    """
    id: str              # e.g. "UNT-48213"
    name: str            # e.g. "Black Sony headphones"
    kind: str            # "Lost" or "Found"
    category: str        # one of CATEGORIES
    description: str     # color, brand, stickers...
    location: str        # one of LOCATIONS (the building)
    when: date           # the day it was lost/found
    spot: str = ""       # optional extra detail, e.g. "2nd floor study area"
    time: str = ""       # optional, e.g. "2:30 PM"
    owner: str = ""      # email (or nickname) of the person who reported it
    status: str = "Active"        # "Active", "Resolved", or "Removed" (by staff)
    photo: bytes | None = None    # the uploaded picture, if any
    lat: float | None = None      # exact pin dropped on the map (optional)
    lon: float | None = None
    secret: str = ""              # FOUND items only: a private detail only the real
                                  # owner would know. Shown only to the finder and staff.

    @property
    def icon(self) -> str:
        """Emoji for this report's category (used when there's no photo)."""
        return CATEGORY_ICONS.get(self.category, "📦")

    @property
    def where(self) -> str:
        """Building plus the extra spot, e.g. 'Willis Library · 2nd floor'."""
        return f"{self.location} · {self.spot}" if self.spot else self.location

    def is_expired(self, today: date | None = None) -> bool:
        """True if an Active report is older than EXPIRY_DAYS (it gets hidden)."""
        today = today or date.today()
        return self.status == "Active" and (today - self.when).days > EXPIRY_DAYS

    @property
    def is_open(self) -> bool:
        """Active and not expired: shown in Browse and used for matching."""
        return self.status == "Active" and not self.is_expired()

    @property
    def has_pin(self) -> bool:
        """True if the reporter dropped an exact pin on the map."""
        return self.lat is not None and self.lon is not None

    @property
    def coords(self) -> tuple[float, float] | None:
        """Where to put this report on a map.

        The exact pin if there is one, otherwise the middle of its building,
        otherwise None (an off-campus report with no pin).
        """
        if self.has_pin:
            return (self.lat, self.lon)
        return CAMPUS_LOCATIONS.get(self.location)


def new_report_id() -> str:
    """Make a report number like 'UNT-48213'."""
    return f"UNT-{random.randint(10000, 99999)}"


@dataclass
class Claim:
    """Someone saying "This found item is mine". Staff approve or reject it."""
    id: int
    report_id: str          # the FOUND report being claimed
    claimer: str            # email of the person claiming it
    answer: str             # their answer to "describe a detail only the owner knows"
    lost_report_id: str = ""  # their own lost report, if they came from Matches
    status: str = "Pending"   # "Pending", "Approved" or "Rejected"
    created_at: str = ""


@dataclass
class Flag:
    """A "Report this post" complaint, waiting for an admin to look at it."""
    id: int
    report_id: str
    reporter: str
    reason: str
    note: str = ""
    status: str = "Open"      # "Open", "Dismissed" or "Removed"
    created_at: str = ""


# ─────────────────────────────────────────────────────────────────────────────
# 3. Sample data (fake reports so the app has something to show)
# ─────────────────────────────────────────────────────────────────────────────

def sample_reports(demo_email: str) -> list[Report]:
    """Return fictional reports. The last three belong to the demo account."""
    today = date.today()

    def days_ago(n: int) -> date:
        return today - timedelta(days=n)

    return [
        # Reports by other (made-up) students
        Report("UNT-10001", "Sony WH-1000XM4 Headphones", "Found", "Headphones & Earbuds",
               "Black Sony over-ear headphones in a gray zipper case.",
               "Willis Library", days_ago(1), "2nd floor study carrels", "3:00 PM", "eagle7732",
               secret="Initials T.E. written inside the case"),
        Report("UNT-10002", "Black Sony headphones", "Found", "Headphones & Earbuds",
               "Noise-canceling headphones left on a chair. Sony logo on the right ear cup.",
               "Sage Hall", days_ago(2), "Lobby", "11:00 AM", "eagle1190",
               secret="Left ear cushion is torn"),
        Report("UNT-10003", "Black Leather Wallet", "Found", "Wallet & Purse",
               "Slim black wallet, no cash inside. Turned in at the register.",
               "Chestnut Hall", days_ago(3), "Café", owner="eagle5521",
               secret="Has a Chick-fil-A gift card inside"),
        Report("UNT-10004", "Honda Car Keys", "Found", "Keys & ID",
               "Honda key fob on a green lanyard.",
               "Highland Street Garage", days_ago(4), "Level 2", owner="eagle3310",
               secret="Small Scrappy the Eagle keychain on the ring"),
        Report("UNT-10005", "iPhone 15 Pro (Space Black)", "Lost", "Electronics",
               "Clear case with a Mean Green sticker on the back.",
               "Wooten Hall", days_ago(5), "Room 120", owner="eagle8870"),
        Report("UNT-10006", "Organic Chemistry Textbook", "Found", "Books & School Supplies",
               "Hardcover, name crossed out on the inside cover.",
               "Science Research Building", days_ago(6), owner="eagle2002",
               secret="Chapter 7 is highlighted in yellow"),
        Report("UNT-10007", "Apple Watch Series 9", "Lost", "Jewelry & Watch",
               "Silver case with a green sport band.",
               "Pohl Recreation Center", days_ago(7), "Weight room", owner="eagle4419"),
        Report("UNT-10008", "Gray North Face Jacket", "Found", "Clothing & Accessories",
               "Men's medium, gray, left on a bench.",
               "University Union", days_ago(2), "Food court", owner="eagle6604",
               secret="A movie ticket stub in the left pocket"),
        # Reports owned by the demo account (shown on "My Reports")
        Report("UNT-20001", "Sony WH-1000XM4 Headphones", "Lost", "Headphones & Earbuds",
               "Black Sony noise-canceling headphones in a gray soft case. Small scratch on "
               "the right cup, EAGLE sticker on the headband.",
               "Willis Library", days_ago(1), "2nd floor, near the west windows", "2:30 PM",
               demo_email),
        Report("UNT-20002", "UNT Eagle ID + Dorm Keys", "Lost", "Keys & ID",
               "Two keys and my student ID on a red keychain.",
               "Kerr Hall", days_ago(12), "Dining hall", owner=demo_email),
        Report("UNT-20003", "Brown Leather Wallet", "Found", "Wallet & Purse",
               "Returned to its owner.", "University Union", days_ago(20), "Bookstore",
               owner=demo_email, status="Resolved"),
    ]


# ─────────────────────────────────────────────────────────────────────────────
# 4. Validation — each function returns an error message, or None if OK
# ─────────────────────────────────────────────────────────────────────────────

def validate_email(email: str) -> str | None:
    email = email.strip().lower()
    if not email:
        return "Please enter your UNT email."
    if not email.endswith(UNT_EMAIL_ENDINGS) or email.startswith("@") or " " in email:
        return "Use your @unt.edu or @my.unt.edu email address."
    return None


def validate_password(password: str, confirm: str | None = None) -> str | None:
    if len(password) < 8:
        return "Password must be at least 8 characters."
    if confirm is not None and password != confirm:
        return "Passwords do not match."
    return None


def validate_name(name: str) -> str | None:
    return None if name.strip() else "Please enter your full name."


def validate_report(name: str, description: str, location: str, spot: str,
                    kind: str = "Lost", secret: str = "") -> str | None:
    if not name.strip():
        return "Add an item name."
    if not description.strip():
        return "Add a short description (color, brand, anything that stands out)."
    if location == OTHER_LOCATION and not spot.strip():
        return "You picked 'Other', so please type where it was in 'Specific spot'."
    if kind == "Found" and len(secret.strip()) < 5:
        return ("Add a private detail only the owner would know. Staff use it to check "
                "claims, so nobody can take an item that isn't theirs.")
    return None


def validate_claim_answer(answer: str) -> str | None:
    if len(answer.strip()) < 10:
        return "Describe the detail in a little more depth (at least 10 characters)."
    return None


# ─────────────────────────────────────────────────────────────────────────────
# 5. Distances (for exact pins)
# ─────────────────────────────────────────────────────────────────────────────

def distance_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distance in meters between two (latitude, longitude) points.

    This is the "haversine" formula: the standard way to measure distance
    on a sphere like the Earth.
    """
    earth_radius_m = 6_371_000
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * earth_radius_m * math.asin(math.sqrt(h))


def nearest_building(lat: float, lon: float, max_distance_m: float = 400) -> str:
    """Name of the campus building closest to a pin, or 'Other' if none is close."""
    best_name, best_distance = OTHER_LOCATION, max_distance_m
    for name, point in CAMPUS_LOCATIONS.items():
        d = distance_m((lat, lon), point)
        if d < best_distance:
            best_name, best_distance = name, d
    return best_name


def describe_distance(meters: float) -> str:
    """Friendly text like 'about 40 m apart'."""
    if meters < 1000:
        return f"about {round(meters / 10) * 10:.0f} m apart"
    return f"about {meters / 1000:.1f} km apart"


# ─────────────────────────────────────────────────────────────────────────────
# 6. Search and matching
# ─────────────────────────────────────────────────────────────────────────────

def search(reports: list[Report], query: str = "", kind: str = "All",
           category: str = "All") -> list[Report]:
    """Keep only the reports that fit the search box and the filters."""
    query = query.strip().lower()
    results = []
    for report in reports:
        text = f"{report.name} {report.category} {report.where} {report.description}".lower()
        if query and query not in text:
            continue                      # search words not found -> skip
        if kind != "All" and report.kind != kind:
            continue                      # wrong type (Lost/Found) -> skip
        if category != "All" and report.category != category:
            continue                      # wrong category -> skip
        results.append(report)
    return results


# Common words that say nothing about an item, so they shouldn't count as "shared".
STOP_WORDS = {"the", "and", "with", "for", "near", "has", "was", "are", "left", "inside",
              "small", "on", "in", "my", "its", "from", "this", "that"}


def words_in(text: str) -> set[str]:
    """Split text into a set of lowercase words, ignoring tiny and common words."""
    return {word for word in re.findall(r"[a-z0-9]+", text.lower())
            if len(word) > 2 and word not in STOP_WORDS}


def match_score(a: Report, b: Report) -> int:
    """How likely (0-100) it is that report a and report b are the same item.

    Points:   same category ............ 45
              same place ............... 25
                 (both have exact pins: within 50 m = 25, 150 m = 15, 300 m = 8;
                  otherwise: same building = 25)
              dates close together ..... up to 15
              shared description words . up to 15 (3 per word)
    A lost report can only match a found report, and closed reports never match.
    """
    if a.kind == b.kind:
        return 0
    if not a.is_open or not b.is_open:     # resolved, removed or expired
        return 0

    score = 0
    if a.has_pin and b.has_pin:
        # Both people dropped exact pins: closer pins earn more points.
        meters = distance_m(a.coords, b.coords)
        if meters <= 50:
            score += 25
        elif meters <= 150:
            score += 15
        elif meters <= 300:
            score += 8
    elif a.location == b.location and a.location != OTHER_LOCATION:
        score += 25

    days_apart = abs((a.when - b.when).days)
    if days_apart <= 1:
        score += 15
    elif days_apart <= 3:
        score += 10
    elif days_apart <= 7:
        score += 5

    shared_words = words_in(a.name + " " + a.description) & words_in(b.name + " " + b.description)
    score += min(15, 3 * len(shared_words))

    if a.category == b.category:
        score += 45
    else:
        score = score // 2   # different category: cut the score in half

    return score


MATCH_THRESHOLD = 50  # scores at or above this count as a "possible match"
#   (50 means the same category alone, 45 points, is not enough: something else must match too)


def find_matches(report: Report, all_reports: list[Report],
                 hidden_pairs: set[tuple[str, str]] = frozenset()) -> list[tuple[Report, int]]:
    """List (other_report, score) pairs for this report, best match first.

    hidden_pairs holds (report_id, other_id) pairs the user marked "Not a match".
    """
    matches = []
    for other in all_reports:
        if other.id == report.id or (report.id, other.id) in hidden_pairs:
            continue
        score = match_score(report, other)
        if score >= MATCH_THRESHOLD:
            matches.append((other, score))
    matches.sort(key=lambda pair: pair[1], reverse=True)  # highest score first
    return matches
