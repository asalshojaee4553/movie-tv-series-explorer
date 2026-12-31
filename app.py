import os
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, abort, flash, redirect, render_template, request, url_for
from models import Movie, UserMovie, db
from omdb_client import OmdbError, get_title, search_titles
from recommendation import recommend_by_favorites, recommend_similar


load_dotenv()

DEMO_MOVIES = [
    {"imdbID": "tt0068646", "Title": "The Godfather", "Year": "1972", "Type": "movie", "Genre": "Crime, Drama", "Plot": "The aging patriarch of an organized crime dynasty transfers control of his clandestine empire to his reluctant son.", "Poster": "https://m.media-amazon.com/images/M/MV5BM2MyNjYxNmYtNjA5NC00ZWMzLWIwZDYtZWE4Y2QzMGMzZTYwXkEyXkFqcGc@._V1_SX300.jpg", "imdbRating": "9.2", "imdbVotes": "2,100,000", "Released": "24 Mar 1972", "Runtime": "175 min", "Director": "Francis Ford Coppola", "Actors": "Marlon Brando, Al Pacino", "Language": "English", "Country": "United States", "Awards": "3 Oscar wins", "is_demo": True},
    {"imdbID": "tt0111161", "Title": "The Shawshank Redemption", "Year": "1994", "Type": "movie", "Genre": "Drama", "Plot": "Two imprisoned men bond over a number of years, finding solace and eventual redemption through acts of common decency.", "Poster": "https://m.media-amazon.com/images/M/MV5BMDAyZWJkYjctN2U0Zi00YmNhLWE1MjYtYWE2ZjMzY2E5ZGEzXkEyXkFqcGc@._V1_SX300.jpg", "imdbRating": "9.3", "imdbVotes": "3,000,000", "Released": "14 Oct 1994", "Runtime": "142 min", "Director": "Frank Darabont", "Actors": "Tim Robbins, Morgan Freeman", "Language": "English", "Country": "United States", "Awards": "7 Oscar nominations", "is_demo": True},
    {"imdbID": "tt0468569", "Title": "The Dark Knight", "Year": "2008", "Type": "movie", "Genre": "Action, Crime, Drama", "Plot": "When the menace known as the Joker wreaks havoc, Batman must accept one of the greatest tests of his ability to fight injustice.", "Poster": "https://m.media-amazon.com/images/M/MV5BMTMxNTMxNjctNmY0Zi00Y2M3LThlMGUtYzM0ZDM2YjQxZWRlXkEyXkFqcGc@._V1_SX300.jpg", "imdbRating": "9.0", "imdbVotes": "3,000,000", "Released": "18 Jul 2008", "Runtime": "152 min", "Director": "Christopher Nolan", "Actors": "Christian Bale, Heath Ledger", "Language": "English", "Country": "United States", "Awards": "2 Oscar wins", "is_demo": True},
    {"imdbID": "tt0133093", "Title": "The Matrix", "Year": "1999", "Type": "movie", "Genre": "Action, Sci-Fi", "Plot": "A computer hacker learns about the true nature of reality and his role in the war against its controllers.", "Poster": "https://m.media-amazon.com/images/M/MV5BNzQzOTk3YTUtMGU3OC00NjQ0LTk0NzAtMDE5NDQzNjY1Y2Q4XkEyXkFqcGc@._V1_SX300.jpg", "imdbRating": "8.7", "imdbVotes": "2,100,000", "Released": "31 Mar 1999", "Runtime": "136 min", "Director": "Lana Wachowski, Lilly Wachowski", "Actors": "Keanu Reeves, Laurence Fishburne", "Language": "English", "Country": "United States", "Awards": "4 Oscar wins", "is_demo": True},
    {"imdbID": "tt0109830", "Title": "Forrest Gump", "Year": "1994", "Type": "movie", "Genre": "Drama, Romance", "Plot": "The presidencies of Kennedy and Johnson unfold through the perspective of an Alabama man with an extraordinary life.", "Poster": "https://m.media-amazon.com/images/M/MV5BNWIwODI0ZGItYTMzZS00YzE1LWE5OTgtYjQzY2RiZTE2NjI1XkEyXkFqcGc@._V1_SX300.jpg", "imdbRating": "8.8", "imdbVotes": "2,300,000", "Released": "06 Jul 1994", "Runtime": "142 min", "Director": "Robert Zemeckis", "Actors": "Tom Hanks, Robin Wright", "Language": "English", "Country": "United States", "Awards": "6 Oscar wins", "is_demo": True},
    {"imdbID": "tt0903747", "Title": "Breaking Bad", "Year": "2008–2013", "Type": "series", "Genre": "Crime, Drama, Thriller", "Plot": "A chemistry teacher diagnosed with cancer turns to manufacturing drugs to secure his family's future.", "Poster": "https://m.media-amazon.com/images/M/MV5BMTQzMTQ3NjYtOWI5OC00Y2M2LTgzZDMtYzM4Y2NhM2Q3N2Y3XkEyXkFqcGc@._V1_SX300.jpg", "imdbRating": "9.5", "imdbVotes": "2,300,000", "Released": "20 Jan 2008", "Runtime": "45 min", "Director": "Vince Gilligan", "Actors": "Bryan Cranston, Aaron Paul", "Language": "English", "Country": "United States", "Awards": "16 Emmy wins", "is_demo": True},
    {"imdbID": "tt0944947", "Title": "Game of Thrones", "Year": "2011–2019", "Type": "series", "Genre": "Action, Adventure, Drama", "Plot": "Nine noble families fight for control over the lands of Westeros.", "Poster": "https://m.media-amazon.com/images/M/MV5BMmI2ZTM3NjctMzU3Mi00YmUyLWI4NjQtYzRmZGI1Mzg5NTEwXkEyXkFqcGc@._V1_SX300.jpg", "imdbRating": "9.2", "imdbVotes": "2,300,000", "Released": "17 Apr 2011", "Runtime": "55 min", "Director": "David Benioff, D. B. Weiss", "Actors": "Emilia Clarke, Peter Dinklage", "Language": "English", "Country": "United States", "Awards": "59 Emmy wins", "is_demo": True},
    {"imdbID": "tt2861424", "Title": "Rick and Morty", "Year": "2013–", "Type": "series", "Genre": "Animation, Adventure, Comedy", "Plot": "An animated series that follows the exploits of a super scientist and his not-so-bright grandson.", "Poster": "https://m.media-amazon.com/images/M/MV5BZDY3Njk2MWQtNGI3MS00YzcwLTk4NmQtOTM3NjgwMDc1ZTc3XkEyXkFqcGc@._V1_SX300.jpg", "imdbRating": "9.1", "imdbVotes": "650,000", "Released": "02 Dec 2013", "Runtime": "23 min", "Director": "Dan Harmon, Justin Roiland", "Actors": "Chris Parnell, Spencer Grammer", "Language": "English", "Country": "United States", "Awards": "2 Emmy wins", "is_demo": True},
    {"imdbID": "tt0108778", "Title": "Friends", "Year": "1994–2004", "Type": "series", "Genre": "Comedy, Romance", "Plot": "Follows the personal and professional lives of six friends living in Manhattan.", "Poster": "https://m.media-amazon.com/images/M/MV5BOTU2YmM3MTAtMzE2Ny00YzVmLWI5YzItNGFkMzY4OWQzYjNlXkEyXkFqcGc@._V1_SX300.jpg", "imdbRating": "8.9", "imdbVotes": "1,200,000", "Released": "22 Sep 1994", "Runtime": "22 min", "Director": "David Crane, Marta Kauffman", "Actors": "Jennifer Aniston, Courteney Cox", "Language": "English", "Country": "United States", "Awards": "6 Emmy wins", "is_demo": True},
]

# The old Amazon-hosted URLs in the sample catalog have expired. Keep these
# sample posters independent from an OMDb key so the demo has visible artwork.
DEMO_POSTERS = {
    "tt0068646": "https://www.originalfilmart.com/cdn/shop/products/the_godfather_1972_30x40_original_film_art_1600x.jpg?v=1608248462",
    "tt0111161": "https://images.moviebuff.com/a90eab3c-e180-4378-bed9-0896d65b76ff?w=1000",
    "tt0468569": "https://filmartgallery.com/cdn/shop/files/The-Dark-Knight-Vintage-Movie-Poster-Original-1-Sheet-27x41_6285163a-8669-42bc-92ec-ad07f8a4ebea.jpg?v=1715828649",
    "tt0133093": "https://images.squarespace-cdn.com/content/v1/5ef39ba2909bf936034233da/1593037171146-7C6NKU2VV4QK6TS3CBUO/TheMatrix.jpg",
    "tt0109830": "https://image.tmdb.org/t/p/original/fI0CRxxyui5iZMcSCr0rwhAnMfP.jpg",
    "tt0903747": "https://image.tmdb.org/t/p/original/m9qXTc8EEKkd2mb3QUajlKGr6YQ.jpg",
    "tt0944947": "https://web.static.nowtv.com/images/NOWTV_2026/Design_Assets/Ents%20%26%20Max/Bespoke%20pages/SEO%20Poster/GameOfThrones_poster.jpg?downsize=3840%3A%2A&output-format=webp&output-quality=75",
    "tt2861424": "https://image.tmdb.org/t/p/original/fByeadDMilLBOmhs3WkpSSaFWXN.jpg",
    "tt0108778": "https://image.tmdb.org/t/p/original/2koX1xLkpTQM4IZebYvKysFW1Nh.jpg",
}


def _number(value):
    try:
        if not value or value == "N/A":
            return None
        return float(str(value).replace(",", ""))
    except (TypeError, ValueError):
        return None


def _movie_values(payload):
    return {
        "imdb_id": payload.get("imdbID"),
        "title": payload.get("Title") or "عنوان نامشخص",
        "year": payload.get("Year"),
        "media_type": payload.get("Type"),
        "genre": payload.get("Genre"),
        "plot": payload.get("Plot"),
        "poster": payload.get("Poster") if payload.get("Poster") != "N/A" else None,
        "imdb_rating": _number(payload.get("imdbRating")),
        "imdb_votes": int(_number(payload.get("imdbVotes")) or 0) or None,
        "released": payload.get("Released"),
        "runtime": payload.get("Runtime"),
        "director": payload.get("Director"),
        "actors": payload.get("Actors"),
        "language": payload.get("Language"),
        "country": payload.get("Country"),
        "awards": payload.get("Awards"),
        "is_demo": bool(payload.get("is_demo", False)),
    }


def _save_movie(payload):
    values = _movie_values(payload)
    if not values["imdb_id"]:
        return None
    movie = Movie.query.filter_by(imdb_id=values["imdb_id"]).first()
    if movie is None:
        movie = Movie(**values)
        db.session.add(movie)
    else:
        for key, value in values.items():
            if value is not None or key == "is_demo":
                setattr(movie, key, value)
    db.session.commit()
    return movie


def _movie_as_dict(movie):
    return {
        "imdb_id": movie.imdb_id,
        "title": movie.title,
        "year": movie.year or "—",
        "media_type": movie.media_type or "movie",
        "genre": movie.genre or "",
        "plot": movie.plot or "",
        "poster": movie.poster or "",
        "imdb_rating": movie.imdb_rating,
        "imdb_votes": movie.imdb_votes,
        "released": movie.released or "—",
        "runtime": movie.runtime or "—",
        "director": movie.director or "—",
        "actors": movie.actors or "—",
        "language": movie.language or "—",
        "country": movie.country or "—",
        "awards": movie.awards or "—",
        "is_demo": movie.is_demo,
    }


def _active_user_entries():
    return UserMovie.query.filter(
        db.or_(
            UserMovie.is_favorite.is_(True),
            UserMovie.is_watched.is_(True),
            UserMovie.want_to_watch.is_(True),
            UserMovie.personal_rating.isnot(None),
        )
    ).all()


def _seed_catalog():
    if not Movie.query.count():
        for payload in DEMO_MOVIES:
            db.session.add(Movie(**_movie_values(payload)))
    # Existing local databases were seeded with expired Amazon image URLs.
    # Refresh only the poster field for these sample records; preserve user data.
    for imdb_id, poster_url in DEMO_POSTERS.items():
        movie = Movie.query.filter_by(imdb_id=imdb_id, is_demo=True).first()
        if movie and movie.poster != poster_url:
            movie.poster = poster_url
    db.session.commit()


def _api_key():
    return os.getenv("OMDB_API_KEY", "").strip()


def _enrich_search_results(search_results):
    if not search_results:
        return []
    api_key = _api_key()
    payloads = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(get_title, api_key, item.get("imdbID", "")): item for item in search_results[:10]}
        for future in as_completed(futures):
            try:
                payloads.append(future.result())
            except OmdbError:
                continue
    payloads.sort(key=lambda item: item.get("Title", "").casefold())
    saved = []
    for payload in payloads:
        movie = _save_movie(payload)
        if movie:
            saved.append(_movie_as_dict(movie))
    return saved


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config.update(
        SECRET_KEY=os.getenv("FLASK_SECRET_KEY", "local-development-key-change-me"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///movie_explorer.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    local_db = Path(app.instance_path) / "movie_explorer.db"
    if "DATABASE_URL" not in os.environ and not local_db.exists():
        shutil.copyfile(Path(app.root_path) / "data/catalog.db", local_db)
    db.init_app(app)

    with app.app_context():
        db.create_all()
        _seed_catalog()

    @app.template_filter("rating")
    def rating_filter(value):
        return f"{value:.1f}" if value is not None else "—"

    @app.route("/")
    def index():
        title_filter = request.args.get("title", "").strip()
        media_type = request.args.get("type", "")
        year_filter = request.args.get("year", "").strip()
        genre_filter = request.args.get("genre", "").strip()
        min_rating = _number(request.args.get("min_rating"))
        try:
            page = max(1, int(request.args.get("page", "1")))
        except (TypeError, ValueError):
            page = 1

        catalog_query = Movie.query.filter(Movie.imdb_rating.isnot(None))
        if title_filter:
            catalog_query = catalog_query.filter(Movie.title.ilike(f"%{title_filter}%"))
        if media_type in {"movie", "series"}:
            catalog_query = catalog_query.filter(Movie.media_type == media_type)
        if year_filter:
            catalog_query = catalog_query.filter(Movie.year.ilike(f"%{year_filter}%"))
        if genre_filter:
            catalog_query = catalog_query.filter(Movie.genre.ilike(f"%{genre_filter}%"))
        if min_rating is not None:
            catalog_query = catalog_query.filter(Movie.imdb_rating >= min_rating)

        catalog_total = catalog_query.count()
        page_size = 24
        total_pages = max(1, (catalog_total + page_size - 1) // page_size)
        page = min(page, total_pages)
        popular = [
            _movie_as_dict(movie)
            for movie in catalog_query.order_by(Movie.imdb_rating.desc(), Movie.title.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        ]
        genre_options = sorted({
            part.strip()
            for genre in db.session.query(Movie.genre).filter(Movie.genre.isnot(None)).all()
            for part in genre[0].split(",")
            if part.strip()
        }, key=str.casefold)
        entries = _active_user_entries()
        dashboard = {
            "stored": len(entries),
            "watched": sum(1 for entry in entries if entry.is_watched),
            "unwatched": sum(1 for entry in entries if not entry.is_watched),
        }
        return render_template(
            "index.html",
            popular=popular,
            demo_mode=not bool(_api_key()),
            dashboard=dashboard,
            title_filter=title_filter,
            selected_type=media_type,
            year_filter=year_filter,
            selected_genre=genre_filter,
            min_rating=request.args.get("min_rating", ""),
            genre_options=genre_options,
            catalog_total=catalog_total,
            page=page,
            total_pages=total_pages,
        )

    @app.route("/search")
    def search():
        query = request.args.get("q", "").strip()
        media_type = request.args.get("type", "")
        year_filter = request.args.get("year", "").strip()
        genre_filter = request.args.get("genre", "").strip().casefold()
        min_rating = _number(request.args.get("min_rating"))
        try:
            page = max(1, min(100, int(request.args.get("page", "1"))))
        except (TypeError, ValueError):
            page = 1
        selected_type = media_type if media_type in {"movie", "series"} else ""
        filter_active = bool(selected_type or year_filter or genre_filter or min_rating is not None)
        results = []
        total_results = 0
        api_pagination = False
        if query:
            if _api_key():
                try:
                    payload = search_titles(_api_key(), query, media_type, page=page)
                    api_results = payload.get("Search", [])
                    total_results = int(_number(payload.get("totalResults")) or len(api_results))
                    results = _enrich_search_results(api_results)
                    api_pagination = bool(api_results)
                    if not results:
                        flash("برای این عبارت نتیجه‌ای از OMDb دریافت نشد.", "info")
                except OmdbError as exc:
                    flash(f"{exc} نتایج محلی نمایش داده می‌شوند.", "warning")
            if not results:
                local = Movie.query.filter(Movie.title.ilike(f"%{query}%"))
                if selected_type:
                    local = local.filter(Movie.media_type == selected_type)
                results = [_movie_as_dict(movie) for movie in local.order_by(Movie.imdb_rating.desc()).limit(30).all()]
                api_pagination = False
        elif filter_active:
            local = Movie.query
            if selected_type:
                local = local.filter(Movie.media_type == selected_type)
            results = [_movie_as_dict(movie) for movie in local.order_by(Movie.imdb_rating.desc(), Movie.title.asc()).all()]
        if selected_type:
            results = [movie for movie in results if movie.get("media_type") == selected_type]
        if year_filter:
            results = [movie for movie in results if year_filter.casefold() in str(movie.get("year", "")).casefold()]
        if genre_filter:
            results = [movie for movie in results if genre_filter in str(movie.get("genre", "")).casefold()]
        if min_rating is not None:
            results = [movie for movie in results if movie.get("imdb_rating") is not None and movie["imdb_rating"] >= min_rating]
        if not api_pagination or year_filter or genre_filter or min_rating is not None:
            total_results = len(results)
        total_pages = max(1, (total_results + 9) // 10)
        api_pagination = api_pagination and total_pages > 1 and not (year_filter or genre_filter or min_rating is not None)
        return render_template(
            "search.html",
            results=results,
            query=query,
            search_active=bool(query or filter_active),
            selected_type=media_type,
            year=year_filter,
            genre=genre_filter,
            min_rating=request.args.get("min_rating", ""),
            page=page,
            total_pages=total_pages,
            total_results=total_results,
            api_pagination=api_pagination,
        )

    @app.route("/movie/<imdb_id>")
    def movie_detail(imdb_id):
        movie = Movie.query.filter_by(imdb_id=imdb_id).first()
        if _api_key():
            try:
                payload = get_title(_api_key(), imdb_id)
                movie = _save_movie(payload)
            except OmdbError as exc:
                if movie is None:
                    flash(str(exc), "warning")
        if movie is None:
            abort(404)
        entry = UserMovie.query.filter_by(imdb_id=imdb_id).first()
        return render_template("detail.html", movie=movie, entry=entry)

    @app.post("/library/<imdb_id>/update")
    def update_library(imdb_id):
        payload = {
            "imdbID": imdb_id,
            "Title": request.form.get("title", "عنوان نامشخص"),
            "Year": request.form.get("year", ""),
            "Type": request.form.get("media_type", "movie"),
            "Genre": request.form.get("genre", ""),
            "Poster": request.form.get("poster", ""),
            "imdbRating": request.form.get("imdb_rating", ""),
        }
        movie = Movie.query.filter_by(imdb_id=imdb_id).first() or _save_movie(payload)
        if movie is None:
            abort(400)
        entry = UserMovie.query.filter_by(imdb_id=imdb_id).first()
        if entry is None:
            entry = UserMovie(imdb_id=imdb_id, movie=movie)
            db.session.add(entry)
        field_name = request.form.get("field", "")
        if field_name == "favorite":
            entry.is_favorite = request.form.get("value") == "1"
        elif field_name == "watched":
            entry.is_watched = request.form.get("value") == "1"
            entry.watched_at = datetime.utcnow() if entry.is_watched else None
        elif field_name == "watchlist":
            entry.want_to_watch = request.form.get("value") == "1"
        elif field_name == "rating":
            value = _number(request.form.get("personal_rating"))
            if value is None or not 0 <= value <= 10:
                flash("امتیاز شخصی باید عددی بین صفر تا ۱۰ باشد.", "warning")
                return redirect(request.referrer or url_for("movie_detail", imdb_id=imdb_id))
            entry.personal_rating = value
        else:
            abort(400)
        if not (
            entry.is_favorite
            or entry.is_watched
            or entry.want_to_watch
            or entry.personal_rating is not None
        ):
            db.session.delete(entry)
        db.session.commit()
        flash("فهرست شخصی به‌روز شد.", "success")
        return redirect(request.referrer or url_for("movie_detail", imdb_id=imdb_id))

    @app.route("/library/<kind>")
    def library(kind):
        config = {
            "favorites": ("علاقه‌مندی‌ها", UserMovie.is_favorite.is_(True)),
            "watched": ("تماشا‌شده‌ها", UserMovie.is_watched.is_(True)),
            "watchlist": ("قصد تماشا", UserMovie.want_to_watch.is_(True)),
        }
        if kind not in config:
            abort(404)
        title, condition = config[kind]
        sort = request.args.get("sort", "title")
        query = request.args.get("q", "").strip()
        ordering = {
            "title": Movie.title.asc(),
            "year": Movie.year.desc(),
            "imdb": Movie.imdb_rating.desc(),
            "personal": UserMovie.personal_rating.desc(),
        }.get(sort, Movie.title.asc())
        entries_query = UserMovie.query.join(Movie).filter(condition)
        if query:
            entries_query = entries_query.filter(Movie.title.ilike(f"%{query}%"))
        entries = entries_query.order_by(ordering).all()
        return render_template("library.html", title=title, kind=kind, entries=entries, sort=sort, query=query)

    @app.route("/recommendations")
    def recommendations():
        candidates = Movie.query.order_by(Movie.title.asc()).all()
        similar_id = request.args.get("similar_to", "").strip()
        selected_movie = Movie.query.filter_by(imdb_id=similar_id).first() if similar_id else None
        sort = request.args.get("sort", "match")
        if selected_movie:
            ranked = recommend_similar(candidates, selected_movie)
            heading = f"عنوان‌های مشابه {selected_movie.title}"
        else:
            favorites = Movie.query.join(UserMovie).filter(UserMovie.is_favorite.is_(True)).all()
            ranked = recommend_by_favorites(candidates, favorites)
            heading = "پیشنهاد بر اساس ژانرهای محبوب شما"
        if sort == "rating":
            ranked.sort(key=lambda item: (-(item[0].imdb_rating or 0), -item[1], item[0].title.casefold()))
        elif sort == "year":
            ranked.sort(key=lambda item: (-(int((item[0].year or "0")[:4]) if (item[0].year or "")[:4].isdigit() else 0), -item[1], item[0].title.casefold()))
        saved_ids = {entry.imdb_id for entry in _active_user_entries()}
        ranked = [item for item in ranked if item[0].imdb_id not in saved_ids]
        catalog = Movie.query.order_by(Movie.title.asc()).all()
        return render_template("recommendations.html", ranked=ranked, catalog=catalog, selected_movie=selected_movie, similar_id=similar_id, sort=sort, heading=heading)

    @app.route("/reports")
    def reports():
        entries = _active_user_entries()
        stored_count = len(entries)
        watched_count = sum(1 for entry in entries if entry.is_watched)
        unwatched_count = stored_count - watched_count
        favorite_ratings = [entry.personal_rating for entry in entries if entry.is_favorite and entry.personal_rating is not None]
        average_favorite_rating = round(sum(favorite_ratings) / len(favorite_ratings), 1) if favorite_ratings else None

        genre_counts = {}
        for entry in entries:
            for genre in entry.movie.genres:
                genre_counts[genre] = genre_counts.get(genre, 0) + 1

        monthly_counts = {}
        for entry in entries:
            if entry.is_watched and entry.watched_at:
                label = entry.watched_at.strftime("%Y-%m")
                monthly_counts[label] = monthly_counts.get(label, 0) + 1
        current = datetime.utcnow()
        month_labels = []
        for offset in range(5, -1, -1):
            month_index = current.month - 1 - offset
            year = current.year + (month_index // 12)
            month = (month_index % 12) + 1
            month_labels.append(f"{year:04d}-{month:02d}")
        return render_template(
            "reports.html",
            stored_count=stored_count,
            watched_count=watched_count,
            unwatched_count=unwatched_count,
            average_favorite_rating=average_favorite_rating,
            genre_labels=list(genre_counts),
            genre_values=list(genre_counts.values()),
            month_labels=month_labels,
            month_values=[monthly_counts.get(label, 0) for label in month_labels],
        )

    @app.cli.command("init-db")
    def init_db_command():
        db.create_all()
        _seed_catalog()
        print("پایگاه داده آماده است.")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1")
