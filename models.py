from datetime import datetime

from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


class Movie(db.Model):
    """Cached catalog data returned by OMDb or bundled demo records."""

    id = db.Column(db.Integer, primary_key=True)
    imdb_id = db.Column(db.String(20), unique=True, nullable=False, index=True)
    title = db.Column(db.String(250), nullable=False, index=True)
    year = db.Column(db.String(30), nullable=True, index=True)
    media_type = db.Column(db.String(20), nullable=True, index=True)
    genre = db.Column(db.String(250), nullable=True, index=True)
    plot = db.Column(db.Text, nullable=True)
    poster = db.Column(db.Text, nullable=True)
    imdb_rating = db.Column(db.Float, nullable=True, index=True)
    imdb_votes = db.Column(db.Integer, nullable=True)
    released = db.Column(db.String(60), nullable=True)
    runtime = db.Column(db.String(40), nullable=True)
    director = db.Column(db.String(250), nullable=True)
    actors = db.Column(db.Text, nullable=True)
    language = db.Column(db.String(150), nullable=True)
    country = db.Column(db.String(150), nullable=True)
    awards = db.Column(db.String(300), nullable=True)
    is_demo = db.Column(db.Boolean, nullable=False, default=False)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    user_entry = db.relationship("UserMovie", back_populates="movie", uselist=False, cascade="all, delete-orphan")

    @property
    def genres(self):
        return [part.strip() for part in (self.genre or "").split(",") if part.strip()]


class UserMovie(db.Model):
    """The local user's personal lists and rating for a catalog title."""

    id = db.Column(db.Integer, primary_key=True)
    imdb_id = db.Column(db.String(20), db.ForeignKey("movie.imdb_id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    is_favorite = db.Column(db.Boolean, nullable=False, default=False, index=True)
    is_watched = db.Column(db.Boolean, nullable=False, default=False, index=True)
    want_to_watch = db.Column(db.Boolean, nullable=False, default=False, index=True)
    personal_rating = db.Column(db.Float, nullable=True)
    watched_at = db.Column(db.DateTime, nullable=True, index=True)

    movie = db.relationship("Movie", back_populates="user_entry")
