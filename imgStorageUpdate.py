OPENVERSE_CLIENT_ID = os.environ.get("OPENVERSE_CLIENT_ID")
OPENVERSE_CLIENT_SECRET = os.environ.get("OPENVERSE_CLIENT_SECRET")
OPENVERSE_TOKEN_URL = "https://api.openverse.org/v1/auth_tokens/token/"
OPENVERSE_UA = {"User-Agent": "DailyWallpaperFetcher/1.0 (github-actions)"}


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


def fetch_all_wallpapers():
    ...
    if OPENVERSE_CLIENT_ID and OPENVERSE_CLIENT_SECRET:
        token = get_openverse_token(OPENVERSE_CLIENT_ID, OPENVERSE_CLIENT_SECRET)
        ...


if __name__ == "__main__":
    fetch_all_wallpapers()