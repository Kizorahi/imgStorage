import os
import random
import datetime
import requests

UNSPLASH_KEY = os.environ.get("UNSPLASH_ACCESS_KEY")
UNSPLASH_API = f"https://api.unsplash.com/photos/random?topics=wallpapers&orientation=landscape&client_id={UNSPLASH_KEY}"
BING_API = "https://www.bing.com/HPImageArchive.aspx?format=js&idx=0&n=1&mkt=de-DE"
WALLHAVEN_API = "https://wallhaven.cc/api/v1/search?categories=100&purity=100&sorting=date_added&order=desc"
WALLHAVEN_ANIME_API = "https://wallhaven.cc/api/v1/search?categories=010&purity=100&sorting=date_added&order=desc"
PICSUM_API = "https://picsum.photos/1920/1080"
PIXABAY_KEY = os.environ.get("PIXABAY_API_KEY")
PIXABAY_API = "https://pixabay.com/api/"
OPENVERSE_CLIENT_ID = os.environ.get("OPENVERSE_CLIENT_ID")
OPENVERSE_CLIENT_SECRET = os.environ.get("OPENVERSE_CLIENT_SECRET")
OPENVERSE_TOKEN_URL = "https://api.openverse.org/v1/auth_tokens/token/"
OPENVERSE_IMAGES_URL = "https://api.openverse.org/v1/images/"
OPENVERSE_QUERIES = [
    "wallpaper landscape",
    "4k wallpaper",
    "desktop wallpaper",
    "mountain landscape",
    "minimalist wallpaper",
    "night sky",
]
CIVITAI_API = "https://civitai.com/api/v1/images"
XIAOZHU_API = "https://img.xjh.me/random_img.php"

VIDEO_EXTS = (".mp4", ".webm", ".mov", ".m4v", ".avi", ".mkv")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
}
OPENVERSE_UA = {
    "User-Agent": "DailyWallpaperFetcher/1.0 (github-actions)"
}


def get_openverse_token(client_id, client_secret):
    res = requests.post(
        OPENVERSE_TOKEN_URL,
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "grant_type": "client_credentials",
        },
        headers=OPENVERSE_UA,
        timeout=20,
    )
    res.raise_for_status()
    return res.json()["access_token"]


def get_pixabay_candidates(params_base, pages_to_try=5):
    try:
        probe = dict(params_base, page=1)
        res = requests.get(PIXABAY_API, params=probe, headers=HEADERS, timeout=15)
        res.raise_for_status()
        total = res.json().get("totalHits", 0)
    except Exception as e:
        return [], str(e)

    per_page = params_base["per_page"]
    total_pages = min((total + per_page - 1) // per_page, 50)

    if total_pages < 1:
        return [], None

    target_ratio = 16 / 9
    tried = set()
    candidates = []

    for _ in range(pages_to_try):
        page = random.randint(1, total_pages)
        if page in tried:
            continue
        tried.add(page)

        try:
            res = requests.get(PIXABAY_API, params=dict(params_base, page=page),
                               headers=HEADERS, timeout=15)
            res.raise_for_status()
            hits = res.json().get("hits", [])
        except Exception as e:
            return [], str(e)

        for h in hits:
            w, hh = h.get("imageWidth"), h.get("imageHeight")
            if not w or not hh:
                continue
            if abs(w / hh - target_ratio) <= 0.15:
                candidates.append(h)

        if len(candidates) >= 5:
            break

    return candidates, None


CIVITAI_HISTORY_FILE = os.path.join(os.getcwd(), "images", "civitai_history.txt")
CIVITAI_HISTORY_LIMIT = 360
XIAOZHU_HISTORY_FILE = os.path.join(os.getcwd(), "images", "xiaozhu_history.txt")
XIAOZHU_HISTORY_LIMIT = 360
OPENVERSE_HISTORY_FILE = os.path.join(os.getcwd(), "images", "openverse_history.txt")
OPENVERSE_HISTORY_LIMIT = 360


def load_history(file_path):
    if not os.path.isfile(file_path):
        return []
    with open(file_path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def save_history(file_path, history, limit):
    history = history[-limit:]
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write("\n".join(str(x) for x in history))


def load_civitai_history():
    return load_history(CIVITAI_HISTORY_FILE)


def save_civitai_history(history):
    save_history(CIVITAI_HISTORY_FILE, history, CIVITAI_HISTORY_LIMIT)


def load_xiaozhu_history():
    return load_history(XIAOZHU_HISTORY_FILE)


def save_xiaozhu_history(history):
    save_history(XIAOZHU_HISTORY_FILE, history, XIAOZHU_HISTORY_LIMIT)


def load_openverse_history():
    return load_history(OPENVERSE_HISTORY_FILE)


def save_openverse_history(history):
    save_history(OPENVERSE_HISTORY_FILE, history, OPENVERSE_HISTORY_LIMIT)


def fetch_wallhaven(url, label):
    res = requests.get(url, headers=HEADERS, timeout=15)
    res.raise_for_status()
    items = res.json().get("data", [])
    if not items:
        return None, "empty response"
    latest = items[0]
    img_bytes = requests.get(latest["path"], headers=HEADERS, timeout=30).content
    return {