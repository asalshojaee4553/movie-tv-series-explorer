import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

with patch.dict(os.environ, DATABASE_URL="sqlite://", OMDB_API_KEY=""):
    import app


class ExplorerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        env = patch.dict(os.environ, DATABASE_URL="sqlite:///" + directory.name + "/test.db", OMDB_API_KEY="")
        env.start()
        self.addCleanup(env.stop)
        self.client = app.create_app().test_client()

    def test_delivery_database(self):
        with sqlite3.connect(Path(__file__).parent / "data/catalog.db") as db:
            self.assertEqual(db.execute("pragma integrity_check").fetchone(), ("ok",))
            self.assertEqual(db.execute("select count(*) from user_movie").fetchone(), (0,))
            self.assertEqual(db.execute("select count(distinct media_type) from movie").fetchone(), (2,))

    def test_pages(self):
        for path in ("/", "/movie/tt0068646", "/search?q=God", "/recommendations",
                     "/reports", "/library/favorites", "/library/watched", "/library/watchlist"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_restart(self):
        for field in ("favorite", "watched", "watchlist", "rating"):
            response = self.client.post("/library/tt0068646/update",
                                        data=dict(field=field, value="1", personal_rating="8.5"))
            self.assertEqual(response.status_code, 302)
        fresh = app.create_app().test_client()
        for kind in ("favorites", "watched", "watchlist"):
            self.assertIn(b"The Godfather", fresh.get("/library/" + kind + "?q=GOD&sort=personal").data)
        report = fresh.get("/reports").data
        self.assertIn(b"<strong>8.5</strong>", report)
        self.assertEqual(report.count(b"<strong>1</strong>"), 2)
