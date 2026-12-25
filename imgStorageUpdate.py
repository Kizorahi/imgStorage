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
            "client_id": client_id.strip(),
            "client_secret": client_secret.strip(),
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


def load_civitai_history():
    if not os.path.isfile(CIVITAI_HISTORY_FILE):
        return []
    with open(CIVITAI_HISTORY_FILE, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def save_civitai_history(history):
    history = history[-CIVITAI_HISTORY_LIMIT:]
    os.makedirs(os.path.dirname(CIVITAI_HISTORY_FILE), exist_ok=True)
    with open(CIVITAI_HISTORY_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(str(x) for x in history))


def load_xiaozhu_history():
    if not os.path.isfile(XIAOZHU_HISTORY_FILE):
        return []
    with open(XIAOZHU_HISTORY_FILE, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def save_xiaozhu_history(history):
    history = history[-XIAOZHU_HISTORY_LIMIT:]
    os.makedirs(os.path.dirname(XIAOZHU_HISTORY_FILE), exist_ok=True)
    with open(XIAOZHU_HISTORY_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(str(x) for x in history))


def load_openverse_history():
    if not os.path.isfile(OPENVERSE_HISTORY_FILE):
        return []
    with open(OPENVERSE_HISTORY_FILE, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def save_openverse_history(history):
    history = history[-OPENVERSE_HISTORY_LIMIT:]
    os.makedirs(os.path.dirname(OPENVERSE_HISTORY_FILE), exist_ok=True)
    with open(OPENVERSE_HISTORY_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(str(x) for x in history))


def fetch_wallhaven(url, label):
    res = requests.get(url, headers=HEADERS, timeout=15)
    res.raise_for_status()
    items = res.json().get("data", [])
    if not items:
        return None, "empty response"
    latest = items[0]
    img_bytes = requests.get(latest["path"], headers=HEADERS, timeout=30).content
    return {
        "title": f"{label} #{latest['id']}",
        "url": latest["url"],
        "resolution": latest["resolution"],
        "bytes": img_bytes,
    }, None


def fetch_all_wallpapers():
    today = datetime.date.today().strftime("%d %B %Y")
    images_dir = os.path.join(os.getcwd(), "images")
    os.makedirs(images_dir, exist_ok=True)

    bing_data = bing_err = None
    unsplash_data = unsplash_err = None
    wallhaven_data = wallhaven_err = None
    wallhaven_anime_data = wallhaven_anime_err = None
    picsum_data = picsum_err = None
    pixabay_data = pixabay_err = None
    civitai_data = civitai_err = None
    xiaozhu_data = xiaozhu_err = None
    openverse_data = openverse_err = None

    # Bing
    try:
        res = requests.get(BING_API, headers=HEADERS, timeout=15)
        res.raise_for_status()
        data = res.json()["images"][0]
        img_bytes = requests.get("https://www.bing.com" + data["url"],
                                 headers=HEADERS, timeout=30).content

        with open(os.path.join(images_dir, "bing.jpg"), "wb") as f:
            f.write(img_bytes)

        bing_data = {
            "title": data.get("title", "Bing Wallpaper"),
            "copyright": data.get("copyright", "Bing"),
        }
        print("Bing added!")
    except Exception as e:
        bing_err = str(e)
        print(f"Error Bing: {e}")

    # Unsplash
    if UNSPLASH_KEY:
        try:
            res = requests.get(UNSPLASH_API, headers=HEADERS, timeout=15)
            res.raise_for_status()
            data = res.json()
            img_bytes = requests.get(data["urls"]["full"],
                                     headers=HEADERS, timeout=30).content

            with open(os.path.join(images_dir, "unsplash.jpg"), "wb") as f:
                f.write(img_bytes)

            unsplash_data = {
                "title": (data.get("alt_description") or "Unsplash Wallpaper").capitalize(),
                "author": f"[{data['user']['name']}]({data['user']['links']['html']})",
            }
            print("Unsplash added!")
        except Exception as e:
            unsplash_err = str(e)
            print(f"Error Unsplash: {e}")

    # Wallhaven Latest
    try:
        data, err = fetch_wallhaven(WALLHAVEN_API, "Wallhaven Latest")
        if data:
            with open(os.path.join(images_dir, "wallhaven.jpg"), "wb") as f:
                f.write(data["bytes"])
            wallhaven_data = {k: v for k, v in data.items() if k != "bytes"}
            print("Wallhaven added!")
        else:
            wallhaven_err = err
            print(f"Error Wallhaven: {err}")
    except Exception as e:
        wallhaven_err = str(e)
        print(f"Error Wallhaven: {e}")

    # Wallhaven Anime
    try:
        data, err = fetch_wallhaven(WALLHAVEN_ANIME_API, "Wallhaven Anime")
        if data:
            with open(os.path.join(images_dir, "wallhaven_anime.jpg"), "wb") as f:
                f.write(data["bytes"])
            wallhaven_anime_data = {k: v for k, v in data.items() if k != "bytes"}
            print("Wallhaven Anime added!")
        else:
            wallhaven_anime_err = err
            print(f"Error Wallhaven Anime: {err}")
    except Exception as e:
        wallhaven_anime_err = str(e)
        print(f"Error Wallhaven Anime: {e}")

    # Picsum
    try:
        res = requests.get(PICSUM_API, headers=HEADERS, timeout=30, allow_redirects=True)
        res.raise_for_status()
        content_type = res.headers.get("Content-Type", "")
        if "image" in content_type:
            with open(os.path.join(images_dir, "picsum.jpg"), "wb") as f:
                f.write(res.content)
            picsum_data = {
                "title": "Picsum Random Photo",
                "url": "https://picsum.photos/1920/1080",
                "final_url": res.url,
            }
            print("Picsum added!")
        else:
            picsum_err = f"unexpected content-type {content_type}"
            print(f"Error Picsum: {picsum_err}")
    except Exception as e:
        picsum_err = str(e)
        print(f"Error Picsum: {e}")

    # Pixabay
    if PIXABAY_KEY:
        try:
            params = {
                "key": PIXABAY_KEY,
                "q": "wallpaper",
                "image_type": "photo",
                "orientation": "horizontal",
                "per_page": 50,
                "safesearch": "true",
                "order": "popular",
            }

            candidates, err = get_pixabay_candidates(params, pages_to_try=5)
            if err:
                pixabay_err = err
            else:
                if not candidates:
                    probe = requests.get(PIXABAY_API, params=dict(params, page=1),
                                         headers=HEADERS, timeout=15)
                    probe.raise_for_status()
                    total = probe.json().get("totalHits", 0)
                    total_pages = min((total + params["per_page"] - 1) // params["per_page"], 50)
                    if total_pages >= 1:
                        page = random.randint(1, total_pages)
                        res = requests.get(PIXABAY_API, params=dict(params, page=page),
                                           headers=HEADERS, timeout=15)
                        res.raise_for_status()
                        hits = res.json().get("hits", [])
                        if hits:
                            candidates = [random.choice(hits)]

                if candidates:
                    chosen = random.choice(candidates)
                    img_url = chosen.get("largeImageURL") or chosen.get("webformatURL")
                    img_bytes = requests.get(img_url, headers=HEADERS, timeout=30).content

                    with open(os.path.join(images_dir, "pixabay.jpg"), "wb") as f:
                        f.write(img_bytes)

                    pixabay_data = {
                        "title": (chosen.get("tags") or "Pixabay Wallpaper").capitalize(),
                        "author": f"[{chosen.get('user', 'Pixabay')}]({chosen.get('pageURL', 'https://pixabay.com')})",
                        "resolution": f"{chosen.get('imageWidth')}x{chosen.get('imageHeight')}",
                        "url": chosen.get("pageURL", "https://pixabay.com"),
                    }
                    print("Pixabay added!")
                else:
                    pixabay_err = "no suitable images found"
                    print(f"Error Pixabay: {pixabay_err}")
        except Exception as e:
            pixabay_err = str(e)
            print(f"Error Pixabay: {e}")

    # Civitai
    try:
        sort = random.choice(["Most Reactions", "Most Comments", "Newest"])
        period = random.choice(["Day", "Week", "Month"]) if sort != "Newest" else None

        civitai_params = {
            "limit": 200,
            "sort": sort,
            "type": "image",
            "nsfw": "false",
            "withMeta": "true",
        }
        if period:
            civitai_params["period"] = period

        res = requests.get(CIVITAI_API, params=civitai_params, headers=HEADERS, timeout=20)
        res.raise_for_status()
        items = res.json().get("items", [])

        history = load_civitai_history()
        used_ids = set(history)

        MIN_RATIO = 1.3
        MAX_RATIO = 2.5

        candidates = []
        for item in items:
            if (item.get("type") or "").lower() != "image":
                continue
            url_lower = (item.get("url") or "").lower()
            if any(ext in url_lower for ext in VIDEO_EXTS):
                continue
            w, h = item.get("width"), item.get("height")
            if not w or not h or h == 0:
                continue
            ratio = w / h
            if MIN_RATIO <= ratio <= MAX_RATIO:
                if str(item.get("id")) not in used_ids:
                    candidates.append(item)

        if not candidates:
            for item in items:
                if (item.get("type") or "").lower() != "image":
                    continue
                w, h = item.get("width"), item.get("height")
                if w and h and MIN_RATIO <= w / h <= MAX_RATIO:
                    candidates.append(item)

        if candidates:
            chosen = random.choice(candidates)
            img_res = requests.get(chosen["url"], headers=HEADERS, timeout=30)
            img_res.raise_for_status()
            content_type = img_res.headers.get("Content-Type", "")
            if content_type.startswith("image/"):
                with open(os.path.join(images_dir, "civitai.jpg"), "wb") as f:
                    f.write(img_res.content)

                history.append(str(chosen["id"]))
                save_civitai_history(history)

                meta = chosen.get("meta") or {}
                prompt = (meta.get("prompt") or "AI generated image").replace("\n", " ")
                civitai_data = {
                    "id": chosen["id"],
                    "prompt": prompt[:200] + ("..." if len(prompt) > 200 else ""),
                    "resolution": f"{chosen['width']}x{chosen['height']}",
                    "url": f"https://civitai.com/images/{chosen['id']}",
                    "author": meta.get("username") or chosen.get("username") or "anonymous",
                }
                print("Civitai added!")
            else:
                civitai_err = f"unexpected content-type {content_type}"
                print(f"Error Civitai: {civitai_err}")
        else:
            civitai_err = "no suitable wide images found in results"
            print(f"Error Civitai: {civitai_err}")
    except Exception as e:
        civitai_err = str(e)
        print(f"Error Civitai: {e}")

    # Xiaozhu
    try:
        xiaozhu_params = {"type": "bg", "ctype": "acg", "return": "302"}
        history = load_xiaozhu_history()
        seen = set(history)

        MAX_ATTEMPTS = 10
        img_url = None
        img_bytes = None

        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                res = requests.get(XIAOZHU_API, params=xiaozhu_params, headers=HEADERS,
                                   timeout=20, allow_redirects=True)
                res.raise_for_status()
            except requests.RequestException as e:
                print(f"  Xiaozhu attempt {attempt}: request error: {e}")
                continue

            if not res.headers.get("Content-Type", "").startswith("image/"):
                print(f"  Xiaozhu attempt {attempt}: not image "
                      f"({res.headers.get('Content-Type')})")
                continue

            final_url = res.url
            if final_url not in seen:
                img_url = final_url
                img_bytes = res.content
                break
            print(f"  Xiaozhu attempt {attempt}: duplicate, retrying...")

        if img_url:
            with open(os.path.join(images_dir, "xiaozhu.jpg"), "wb") as f:
                f.write(img_bytes)

            history.append(img_url)
            save_xiaozhu_history(history)

            xiaozhu_data = {
                "url": img_url,
                "size_kb": len(img_bytes) // 1024,
            }
            print("Xiaozhu added!")
        else:
            xiaozhu_err = "no new unique image found after attempts"
            print(f"Error Xiaozhu: {xiaozhu_err}")
    except Exception as e:
        xiaozhu_err = str(e)
        print(f"Error Xiaozhu: {e}")

    # Openverse
    if OPENVERSE_CLIENT_ID and OPENVERSE_CLIENT_SECRET:
        try:
            token = get_openverse_token(OPENVERSE_CLIENT_ID, OPENVERSE_CLIENT_SECRET)
            auth_headers = {**OPENVERSE_UA, "Authorization": f"Bearer {token}"}

            history = load_openverse_history()
            used_ids = set(history)
            target_ratio = 16 / 9
            max_ratio_diff = 0.18
            min_width = 1200

            queries = list(OPENVERSE_QUERIES)
            random.shuffle(queries)

            scored_candidates = []
            for query in queries[:3]:
                pages = [1, 2, 3, 4, 5]
                random.shuffle(pages)
                for page in pages[:2]:
                    params = {
                        "q": query,
                        "aspect_ratio": "wide",
                        "license": "cc0,pdm,by",
                        "page_size": 50,
                        "page": page,
                    }
                    res = requests.get(OPENVERSE_IMAGES_URL, params=params,
                                       headers=auth_headers, timeout=20)
                    res.raise_for_status()
                    results = res.json().get("results", [])

                    for item in results:
                        item_id = str(item.get("id") or "")
                        if not item_id or item_id in used_ids:
                            continue
                        w, h = item.get("width"), item.get("height")
                        if not w or not h or h == 0 or w < min_width:
                            continue
                        diff = abs((w / h) - target_ratio)
                        if diff <= max_ratio_diff:
                            scored_candidates.append((diff, item))
                if len(scored_candidates) >= 12:
                    break

            scored_candidates.sort(key=lambda pair: pair[0])

            chosen = None
            img_bytes = None
            used_url = None

            for _, item in scored_candidates[:12]:
                for url in (item.get("url"), item.get("thumbnail")):
                    if not url:
                        continue
                    try:
                        img_res = requests.get(url, headers=HEADERS, timeout=25)
                        img_res.raise_for_status()
                        if img_res.headers.get("Content-Type", "").startswith("image/"):
                            chosen = item
                            img_bytes = img_res.content
                            used_url = url
                            break
                    except requests.RequestException:
                        continue
                if img_bytes:
                    break

            if chosen and img_bytes:
                with open(os.path.join(images_dir, "openverse.jpg"), "wb") as f:
                    f.write(img_bytes)

                history.append(str(chosen["id"]))
                save_openverse_history(history)

                w, h = chosen.get("width"), chosen.get("height")
                res_str = f"{w}x{h}" if w and h else "unknown"
                creator = chosen.get("creator") or "Openverse"
                creator_url = chosen.get("creator_url")
                author_md = f"[{creator}]({creator_url})" if creator_url else creator

                openverse_data = {
                    "title": chosen.get("title") or "Openverse Wallpaper",
                    "author": author_md,
                    "license": f"{chosen.get('license', '')} {chosen.get('license_version', '')}".strip(),
                    "resolution": res_str,
                    "url": chosen.get("foreign_landing_url") or used_url,
                }
                print("Openverse added!")
            else:
                openverse_err = "no new 16:9-like downloadable image found"
                print(f"Error Openverse: {openverse_err}")
        except Exception as e:
            openverse_err = str(e)
            print(f"Error Openverse: {e}")

    readme_content = "# Daily Wallpaper Storage\n\n"

    # 1. Bing
    readme_content += "## 1. Bing Wallpaper (`bing.jpg`)\n"
    if bing_data:
        readme_content += f"""![Bing](images/bing.jpg)
* **Заголовок:** {bing_data['title']}
* **Описание:** {bing_data['copyright']}
* **Дата:** {today}

"""
    else:
        readme_content += f"{bing_err}\n\n"
    readme_content += "---\n\n"

    # 2. Unsplash
    readme_content += "## 2. Unsplash (`unsplash.jpg`)\n"
    if unsplash_data:
        readme_content += f"""![Unsplash](images/unsplash.jpg)
* **Описание:** {unsplash_data['title']}
* **Дата:** {today}
* **Автор:** {unsplash_data['author']}

"""
    else:
        readme_content += f"{unsplash_err}\n\n"
    readme_content += "---\n\n"

    # 3. Wallhaven
    readme_content += "## 3. Wallhaven (`wallhaven.jpg`)\n"
    if wallhaven_data:
        readme_content += f"""![Wallhaven](images/wallhaven.jpg)
* **Заголовок:** [{wallhaven_data['title']}]({wallhaven_data['url']})
* **Разрешение:** {wallhaven_data['resolution']}
* **Дата:** {today}

"""
    else:
        readme_content += f"{wallhaven_err}\n\n"
    readme_content += "---\n\n"

    # 4. Wallhaven Anime
    readme_content += "## 4. Wallhaven Anime (`wallhaven_anime.jpg`)\n"
    if wallhaven_anime_data:
        readme_content += f"""![Wallhaven Anime](images/wallhaven_anime.jpg)
* **Заголовок:** [{wallhaven_anime_data['title']}]({wallhaven_anime_data['url']})
* **Разрешение:** {wallhaven_anime_data['resolution']}
* **Дата:** {today}

"""
    else:
        readme_content += f"{wallhaven_anime_err}\n\n"
    readme_content += "---\n\n"

    # 5. Picsum
    readme_content += "## 5. Picsum (`picsum.jpg`)\n"
    if picsum_data:
        readme_content += f"""![Picsum](images/picsum.jpg)
* **Заголовок:** {picsum_data['title']}
* **Источник:** [{picsum_data['final_url']}]({picsum_data['final_url']})
* **Дата:** {today}

"""
    else:
        readme_content += f"{picsum_err}\n\n"
    readme_content += "---\n\n"

    # 6. Pixabay
    readme_content += "## 6. Pixabay (`pixabay.jpg`)\n"
    if pixabay_data:
        readme_content += f"""![Pixabay](images/pixabay.jpg)
* **Заголовок:** {pixabay_data['title']}
* **Разрешение:** {pixabay_data['resolution']}
* **Источник:** [{pixabay_data['url']}]({pixabay_data['url']})
* **Автор:** {pixabay_data['author']}
* **Дата:** {today}

"""
    else:
        readme_content += f"{pixabay_err}\n\n"
    readme_content += "---\n\n"

    # 7. Civitai
    readme_content += "## 7. Civitai AI Image (`civitai.jpg`)\n"
    if civitai_data:
        readme_content += f"""![Civitai](images/civitai.jpg)
* **ID:** [{civitai_data['id']}]({civitai_data['url']})
* **Разрешение:** {civitai_data['resolution']}
* **Автор:** {civitai_data['author']}
* **Промпт:** {civitai_data['prompt']}
* **Дата:** {today}

"""
    else:
        readme_content += f"{civitai_err}\n\n"
    readme_content += "---\n\n"

    # 8. Xiaozhu
    readme_content += "## 8. Xiaozhu (`xiaozhu.jpg`)\n"
    if xiaozhu_data:
        readme_content += f"""![Xiaozhu](images/xiaozhu.jpg)
* **Источник:** [岁月小筑](https://xjh.me/)
* **Прямой URL:** [{xiaozhu_data['url']}]({xiaozhu_data['url']})
* **Разрешение:** 1920×1080
* **Дата:** {today}

"""
    else:
        readme_content += f"{xiaozhu_err}\n\n"
    readme_content += "---\n\n"

    # 9. Openverse
    readme_content += "## 9. Openverse (`openverse.jpg`)\n"
    if openverse_data:
        readme_content += f"""![Openverse](images/openverse.jpg)
* **Заголовок:** {openverse_data['title']}
* **Разрешение:** {openverse_data['resolution']}
* **Лицензия:** {openverse_data['license']}
* **Источник:** [{openverse_data['url']}]({openverse_data['url']})
* **Автор:** {openverse_data['author']}
* **Дата:** {today}

"""
    else:
        readme_content += f"{openverse_err or 'missing credentials'}\n\n"

    with open(os.path.join(os.getcwd(), "README.md"), "w", encoding="utf-8") as f:
        f.write(readme_content)


if __name__ == "__main__":
    fetch_all_wallpapers()