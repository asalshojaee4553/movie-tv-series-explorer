from collections import Counter


def parse_genres(value):
    return {part.strip().casefold() for part in (value or "").split(",") if part.strip()}


def recommend_by_favorites(candidates, favorite_movies):
    """Rank catalog candidates by the user's favorite-genre frequency.

    Genre weights are counted across favorites. A candidate score is the share
    of its genres that match the weighted preference profile (0 to 1).
    Runtime for bounded genre lists: O((F + C) * G + C log C), including ranking the candidates.
    """
    weights = Counter()
    for movie in favorite_movies:
        weights.update(parse_genres(movie.genre))
    total_weight = sum(weights.values())
    if not weights:
        return []

    ranked = []
    for movie in candidates:
        genres = parse_genres(movie.genre)
        if not genres:
            continue
        matched = {genre for genre in genres if genre in weights}
        if not matched:
            continue
        score = sum(weights[genre] for genre in matched) / total_weight
        ranked.append((movie, score, sorted(matched)))
    ranked.sort(key=lambda item: (-item[1], -(item[0].imdb_rating or 0), item[0].title.casefold()))
    return ranked


def recommend_similar(candidates, selected_movie):
    """Rank catalog candidates by genre Jaccard similarity to a selected title.

    Runtime for bounded genre lists: O(C * G + C log C), including ranking the candidates.
    """
    selected_genres = parse_genres(selected_movie.genre)
    if not selected_genres:
        return []

    ranked = []
    for movie in candidates:
        if movie.imdb_id == selected_movie.imdb_id:
            continue
        genres = parse_genres(movie.genre)
        if not genres:
            continue
        intersection = selected_genres & genres
        if not intersection:
            continue
        score = len(intersection) / len(selected_genres | genres)
        ranked.append((movie, score, sorted(intersection)))
    ranked.sort(key=lambda item: (-item[1], -(item[0].imdb_rating or 0), item[0].title.casefold()))
    return ranked
