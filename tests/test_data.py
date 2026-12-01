"""
Tests for data.py and db.py.   Run them with:   python -m unittest

A test creates a small situation and checks the result is what we expect.
If someone changes the matching rules by accident, these tests will fail
and tell you exactly which rule broke.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from datetime import date, timedelta

from lostfound import data, db
from lostfound.data import Report


def make_report(kind, **changes):
    """A quick report for tests. Pass changes like location='Sage Hall'."""
    fields = dict(id=kind, name="Black headphones", kind=kind,
                  category="Headphones & Earbuds", description="Sony black case",
                  location="Willis Library", when=date.today())
    fields.update(changes)
    return Report(**fields)


class ValidationTests(unittest.TestCase):
    def test_email(self):
        self.assertIsNone(data.validate_email("eagle@my.unt.edu"))
        self.assertIsNone(data.validate_email("  Prof@UNT.edu "))
        self.assertIsNotNone(data.validate_email("eagle@gmail.com"))
        self.assertIsNotNone(data.validate_email("@unt.edu"))
        self.assertIsNotNone(data.validate_email(""))

    def test_password(self):
        self.assertIsNotNone(data.validate_password("short"))
        self.assertIsNone(data.validate_password("longenough"))
        self.assertIsNotNone(data.validate_password("longenough", "different1"))

    def test_report(self):
        self.assertIsNone(data.validate_report("Keys", "silver", "Kerr Hall", ""))
        self.assertIsNotNone(data.validate_report(" ", "silver", "Kerr Hall", ""))
        self.assertIsNotNone(data.validate_report("Keys", "", "Kerr Hall", ""))
        self.assertIsNotNone(data.validate_report("Keys", "silver", data.OTHER_LOCATION, ""))


class MatchingTests(unittest.TestCase):
    def test_strong_match(self):
        self.assertGreaterEqual(data.match_score(make_report("Lost"), make_report("Found")), 85)

    def test_lost_never_matches_lost(self):
        self.assertEqual(data.match_score(make_report("Lost", id="a"),
                                          make_report("Lost", id="b")), 0)

    def test_resolved_never_matches(self):
        self.assertEqual(data.match_score(make_report("Lost"),
                                          make_report("Found", status="Resolved")), 0)

    def test_different_category_is_not_a_match(self):
        other = make_report("Found", category="Keys & ID")
        self.assertLess(data.match_score(make_report("Lost"), other), data.MATCH_THRESHOLD)

    def test_far_away_scores_lower(self):
        near = data.match_score(make_report("Lost"), make_report("Found"))
        far = data.match_score(make_report("Lost"), make_report(
            "Found", location="Wooten Hall", when=date.today() - timedelta(days=30)))
        self.assertLess(far, near)

    def test_find_matches_order_and_hiding(self):
        lost = make_report("Lost", id="L")
        best = make_report("Found", id="F1")
        okay = make_report("Found", id="F2", location="Sage Hall",
                           when=date.today() - timedelta(days=2))
        result = data.find_matches(lost, [lost, best, okay])
        self.assertEqual([r.id for r, _ in result], ["F1", "F2"])
        result = data.find_matches(lost, [lost, best, okay], hidden_pairs={("L", "F1")})
        self.assertEqual([r.id for r, _ in result], ["F2"])

    def test_search(self):
        reports = data.sample_reports("me@unt.edu")
        self.assertTrue(all("willis" in r.where.lower() for r in data.search(reports, "willis")))
        self.assertTrue(all(r.kind == "Lost" for r in data.search(reports, kind="Lost")))
        self.assertEqual(data.search(reports, "zzzz"), [])


class PinTests(unittest.TestCase):
    WILLIS = data.CAMPUS_LOCATIONS["Willis Library"]

    def test_distance(self):
        self.assertEqual(data.distance_m(self.WILLIS, self.WILLIS), 0)
        # 0.001 degrees of latitude is about 111 meters
        d = data.distance_m((33.0, -97.0), (33.001, -97.0))
        self.assertAlmostEqual(d, 111, delta=1)

    def test_nearest_building(self):
        self.assertEqual(data.nearest_building(33.21020, -97.14905), "Willis Library")
        self.assertEqual(data.nearest_building(33.21210, -97.14670), "Sage Hall")
        self.assertEqual(data.nearest_building(32.7767, -96.7970), data.OTHER_LOCATION)  # Dallas

    def test_coords(self):
        pinned = make_report("Lost", lat=33.21, lon=-97.15)
        self.assertTrue(pinned.has_pin)
        self.assertEqual(pinned.coords, (33.21, -97.15))
        unpinned = make_report("Lost")
        self.assertFalse(unpinned.has_pin)
        self.assertEqual(unpinned.coords, self.WILLIS)       # falls back to the building
        self.assertIsNone(make_report("Lost", location=data.OTHER_LOCATION).coords)

    def test_close_pins_score_higher(self):
        lost = make_report("Lost", lat=33.21000, lon=-97.15000)
        near = make_report("Found", lat=33.21020, lon=-97.15000)   # about 22 m
        far = make_report("Found", lat=33.21200, lon=-97.15000)    # about 222 m
        self.assertGreater(data.match_score(lost, near), data.match_score(lost, far))
        same_building = data.match_score(make_report("Lost"), make_report("Found"))
        self.assertEqual(data.match_score(lost, near), same_building)   # full 25 place points

    def test_pin_and_no_pin_falls_back_to_building(self):
        lost = make_report("Lost", lat=33.21014, lon=-97.14901)
        found = make_report("Found")                               # same building, no pin
        same_building = data.match_score(make_report("Lost"), make_report("Found"))
        self.assertEqual(data.match_score(lost, found), same_building)


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        # Use a throwaway database file so tests never touch the real one.
        self.folder = tempfile.TemporaryDirectory()
        self.original_path = db.DB_PATH
        db.DB_PATH = os.path.join(self.folder.name, "test.db")
        db.init_db()

    def tearDown(self):
        db.DB_PATH = self.original_path
        self.folder.cleanup()

    def test_demo_account_and_samples(self):
        user = db.check_login(db.DEMO_EMAIL, db.DEMO_PASSWORD)
        self.assertEqual(user["name"], db.DEMO_NAME)
        mine = [r for r in db.all_reports() if r.owner == db.DEMO_EMAIL]
        self.assertEqual(len(mine), 3)
        headphones = db.get_report("UNT-20001")
        # The Figma wireframe shows 2 possible matches for the lost headphones.
        self.assertEqual(len(data.find_matches(headphones, db.all_reports())), 2)

    def test_signup_and_login(self):
        self.assertIsNone(db.create_user("Sam", "Sam@my.unt.edu", "password1"))
        self.assertIsNotNone(db.create_user("Sam", "sam@my.unt.edu", "password1"))  # duplicate
        self.assertIsNotNone(db.check_login("sam@my.unt.edu", "password1"))
        self.assertIsNone(db.check_login("sam@my.unt.edu", "wrongpass"))
        self.assertIsNone(db.check_login("nobody@unt.edu", "password1"))

    def test_add_resolve_delete(self):
        report = db.add_report(make_report("Lost", id="UNT-20001", owner="x@unt.edu",
                                           photo=b"fake-image-bytes"))
        self.assertNotEqual(report.id, "UNT-20001")      # ID was taken, so a new one was picked
        saved = db.get_report(report.id)
        self.assertEqual(saved.photo, b"fake-image-bytes")
        db.set_status([report.id], "Resolved")
        self.assertEqual(db.get_report(report.id).status, "Resolved")
        db.delete_report(report.id)
        self.assertIsNone(db.get_report(report.id))

    def test_pin_is_saved(self):
        report = db.add_report(make_report("Found", id="PIN-1", owner="x@unt.edu",
                                           lat=33.21012, lon=-97.15034))
        saved = db.get_report(report.id)
        self.assertEqual((saved.lat, saved.lon), (33.21012, -97.15034))

    def test_old_database_gets_upgraded(self):
        # A database from the earlier version had no lat/lon columns.
        with db.connect() as conn:
            conn.execute("DROP TABLE reports")
            conn.execute("""CREATE TABLE reports (id TEXT PRIMARY KEY, name TEXT, kind TEXT,
                category TEXT, description TEXT, location TEXT, spot TEXT, when_date TEXT,
                time TEXT, owner TEXT, status TEXT, photo BLOB, created_at TEXT)""")
        db.init_db()                                                # should add the columns
        db.add_report(make_report("Lost", id="OLD-1", owner="x@unt.edu", lat=1.0, lon=2.0))
        self.assertEqual(db.get_report("OLD-1").lat, 1.0)

    def test_hidden_matches(self):
        db.hide_match("a@unt.edu", "R1", "R2")
        db.hide_match("a@unt.edu", "R1", "R2")   # twice is fine
        self.assertEqual(db.hidden_matches("a@unt.edu"), {("R1", "R2")})
        self.assertEqual(db.hidden_matches("b@unt.edu"), set())


if __name__ == "__main__":
    unittest.main()
