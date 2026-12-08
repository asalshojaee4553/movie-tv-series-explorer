PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS movie (
    id INTEGER PRIMARY KEY,
    imdb_id VARCHAR(20) NOT NULL UNIQUE,
    title VARCHAR(250) NOT NULL,
    year VARCHAR(30),
    media_type VARCHAR(20),
    genre VARCHAR(250),
    plot TEXT,
    poster TEXT,
    imdb_rating FLOAT,
    imdb_votes INTEGER,
    released VARCHAR(60),
    runtime VARCHAR(40),
    director VARCHAR(250),
    actors TEXT,
    language VARCHAR(150),
    country VARCHAR(150),
    awards VARCHAR(300),
    is_demo BOOLEAN NOT NULL DEFAULT 0,
    updated_at DATETIME NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_movie_imdb_id ON movie(imdb_id);
CREATE INDEX IF NOT EXISTS ix_movie_title ON movie(title);
CREATE INDEX IF NOT EXISTS ix_movie_year ON movie(year);
CREATE INDEX IF NOT EXISTS ix_movie_media_type ON movie(media_type);
CREATE INDEX IF NOT EXISTS ix_movie_genre ON movie(genre);
CREATE INDEX IF NOT EXISTS ix_movie_imdb_rating ON movie(imdb_rating);

CREATE TABLE IF NOT EXISTS user_movie (
    id INTEGER PRIMARY KEY,
    imdb_id VARCHAR(20) NOT NULL UNIQUE REFERENCES movie(imdb_id) ON DELETE CASCADE,
    is_favorite BOOLEAN NOT NULL DEFAULT 0,
    is_watched BOOLEAN NOT NULL DEFAULT 0,
    want_to_watch BOOLEAN NOT NULL DEFAULT 0,
    personal_rating FLOAT,
    watched_at DATETIME
);

CREATE INDEX IF NOT EXISTS ix_user_movie_imdb_id ON user_movie(imdb_id);
CREATE INDEX IF NOT EXISTS ix_user_movie_is_favorite ON user_movie(is_favorite);
CREATE INDEX IF NOT EXISTS ix_user_movie_is_watched ON user_movie(is_watched);
CREATE INDEX IF NOT EXISTS ix_user_movie_want_to_watch ON user_movie(want_to_watch);
CREATE INDEX IF NOT EXISTS ix_user_movie_watched_at ON user_movie(watched_at);
