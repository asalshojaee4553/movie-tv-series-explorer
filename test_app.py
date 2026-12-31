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

    @patch.dict(os.environ, OMDB_API_KEY="test")
    @patch("omdb_client.requests.get")
    def test_filtered_second_page(self, request):
        from unittest.mock import Mock
        from html.parser import HTMLParser

        class Links(HTMLParser):
            next_url = None

            def handle_starttag(self, tag, attrs):
                url = dict(attrs).get("href", "")
                if tag == "a" and "page=2" in url:
                    self.next_url = url

        def respond(url, params, timeout):
            if "s" in params:
                data = {"totalResults": "11", "Search": [{"imdbID": "tt" + str(params["page"])}]}
            else:
                second = params["i"] == "tt2"
                data = dict(imdbID=params["i"], Title="Target" if second else "First",
                            Genre="Drama" if second else "Comedy", Year="2020", imdbRating="9", Type="movie")
            return Mock(status_code=200, ok=True, json=lambda: data)

        request.side_effect = respond
        first = self.client.get("/search?q=Test&type=movie&genre=Drama&year=2020&min_rating=8")
        self.assertNotIn(b"First", first.data)
        links = Links()
        links.feed(first.text)
        self.assertIsNotNone(links.next_url)
        for part in ("genre=drama", "year=2020", "min_rating=8", "type=movie", "q=Test"):
            self.assertIn(part, links.next_url)
        self.assertIn(b"Target", self.client.get(links.next_url).data)

    def test_local_filters(self):
        page = self.client.get("/search?type=movie&year=1972&genre=Drama&min_rating=9")
        self.assertIn(b"The Godfather", page.data)
        self.assertNotIn(b"Breaking Bad", page.data)

    def test_multi_genre_report(self):
        self.client.post("/library/tt0068646/update", data=dict(field="favorite", value="1"))
        page = self.client.get("/reports")
        self.assertIn(b"storedCount: 1", page.data)
        self.assertIn(b"genreValues: [1, 1]", page.data)
        self.assertIn(b"monthValues: [0, 0, 0, 0, 0, 0]", page.data)

    def test_genre_weights_and_jaccard(self):
        from recommendation import recommend_by_favorites, recommend_similar
        from models import Movie
        a = Movie(imdb_id="a", title="A", genre="Drama, Crime")
        b = Movie(imdb_id="b", title="B", genre="drama")
        c = Movie(imdb_id="c", title="C", genre="Crime, Action")
        self.assertEqual(recommend_by_favorites([c, b], [a, b]),
                         [(b, 2/3, ["drama"]), (c, 1/3, ["crime"])])
        self.assertEqual(recommend_similar([a, b, c], a),
                         [(b, 1/2, ["drama"]), (c, 1/3, ["crime"])])
        self.assertEqual(recommend_by_favorites([a], []), [])

    def test_recommendation_sort_and_saved_exclusion(self):
        from flask import template_rendered
        self.client.post("/library/tt0068646/update", data=dict(field="favorite", value="1"))
        contexts = []

        def capture(sender, context, **kwargs):
            contexts.append(context)

        with template_rendered.connected_to(capture, self.client.application):
            for order in ("rating", "year"):
                self.client.get("/recommendations?sort=" + order)
                movies = [item[0] for item in contexts[-1]["ranked"]]
                self.assertGreater(len(movies), 1)
                self.assertNotIn("tt0068646", [movie.imdb_id for movie in movies])
                values = [m.imdb_rating if order == "rating" else m.year[:4] for m in movies]
                self.assertEqual(values, sorted(values, reverse=True))
