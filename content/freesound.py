"""Подбор CC0-эффектов и загрузка MP3-превью для локального монтажа."""

import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


API = "https://freesound.org/apiv2"
FIELDS = "id,name,duration,license,previews"
CC0 = "creativecommons.org/publicdomain/zero/1.0"


def api_key():
    key = os.getenv("FREESOUND_API_KEY")
    if not key:
        from dotenv import dotenv_values

        key = dotenv_values(Path(__file__).with_name(".env")).get("FREESOUND_API_KEY")
    if not key or not key.strip():
        raise ValueError("Для загрузки звуков задайте FREESOUND_API_KEY в окружении или content/.env")
    return key.strip()


def select_sound(config):
    import requests

    limit = float(config["max_duration"])
    params = {"fields": FIELDS}
    if "id" in config:
        url = f"{API}/sounds/{int(config['id'])}/"
    else:
        url = f"{API}/search/"
        params.update({
            "query": config["query"],
            "filter": f'duration:[0.1 TO {limit}] license:"Creative Commons 0"',
            "sort": "rating_desc",
            "page_size": 5,
        })
    response = requests.get(url, params=params, headers={"Authorization": f"Token {api_key()}"}, timeout=30)
    response.raise_for_status()
    data = response.json()
    candidates = [data] if "id" in config else data["results"]
    for sound in candidates:
        license_url = sound["license"].rstrip("/")
        if license_url not in (f"http://{CC0}", f"https://{CC0}", "Creative Commons 0"):
            continue
        preview = sound["previews"].get("preview-hq-mp3", "")
        if 0.1 <= sound["duration"] <= limit and preview.startswith("https://cdn.freesound.org/"):
            return sound
    raise ValueError(f"Freesound не нашёл подходящий CC0 MP3 для {config}")


def fetch_preview(config, target):
    """Публикуем проверенный файл целиком, сохраняя уже выбранный монтажёром звук."""
    import requests

    try:
        sound = select_sound(config)
        response = requests.get(sound["previews"]["preview-hq-mp3"], timeout=30)
        response.raise_for_status()
    except requests.RequestException as exc:
        status = f"HTTP {exc.response.status_code}" if exc.response is not None else "ошибка сети"
        raise ValueError(f"Freesound, {target.name} — {status}") from None

    with TemporaryDirectory(dir=target.parent) as temp:
        download = Path(temp) / "preview.mp3"
        download.write_bytes(response.content)
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-f", "mp3", "-i", str(download),
            "-map", "0:a:0", "-f", "null", "-",
        ], check=True)
        try:
            target.hardlink_to(download)
        except FileExistsError:
            if target.is_file():
                return
            raise
    print(f"{target.name} ← {sound['name']} · CC0 · https://freesound.org/s/{sound['id']}/")
