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
    except requests.RequestException as exc:
        raise OmdbError("ارتباط با سرویس OMDb برقرار نشد.") from exc

    if response.status_code == 429:
        raise OmdbError("سهمیه‌ی درخواست OMDb تمام شده است؛ بعداً دوباره تلاش کن.")

    try:
        payload = response.json()
    except ValueError:
        payload = None

    if response.status_code in {401, 403}:
        if isinstance(payload, dict) and "api key" in str(payload.get("Error", "")).casefold():
            raise OmdbError("OMDb کلید API را نپذیرفت؛ فعال بودن و صحت کلید را بررسی کن.")
        raise OmdbError(f"پاسخ HTTP {response.status_code} دریافت شد؛ OMDb یا مسیر پروکسی درخواست را رد کرد.")

    if not response.ok:
        raise OmdbError(f"OMDb درخواست را با خطای HTTP {response.status_code} رد کرد.")
    if not isinstance(payload, dict):
        raise OmdbError("پاسخ OMDb قابل‌خواندن نیست.")
    if payload.get("Response") == "False":
        raise OmdbError(payload.get("Error", "نتیجه‌ای از OMDb دریافت نشد."))
    return payload


def search_titles(api_key, title, media_type="", page=1):
    params = {"s": title, "page": page}
    if media_type in {"movie", "series"}:
        params["type"] = media_type
    return request_omdb(api_key, **params)


def get_title(api_key, imdb_id):
    return request_omdb(api_key, i=imdb_id, plot="full")

