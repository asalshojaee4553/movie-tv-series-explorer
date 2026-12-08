import requests


OMDB_URL = "https://www.omdbapi.com/"


class OmdbError(Exception):
    """Raised when OMDb cannot return a usable response."""


def request_omdb(api_key, **params):
    if not api_key:
        raise OmdbError("کلید OMDb تنظیم نشده است.")
    try:
        response = requests.get(
            OMDB_URL,
            params={"apikey": api_key, **params},
            timeout=8,
        )
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise OmdbError("ارتباط با سرویس OMDb برقرار نشد.") from exc

    if payload.get("Response") == "False":
        raise OmdbError(payload.get("Error", "نتیجه‌ای از OMDb دریافت نشد."))
    return payload


def search_titles(api_key, title, media_type=""):
    params = {"s": title, "page": 1}
    if media_type in {"movie", "series"}:
        params["type"] = media_type
    payload = request_omdb(api_key, **params)
    return payload.get("Search", [])


def get_title(api_key, imdb_id):
    return request_omdb(api_key, i=imdb_id, plot="full")
