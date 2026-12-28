import argparse
import base64
import hashlib
import json
import math
import mimetypes
import os
import random
import shutil
import subprocess
import time
import wave
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFilter, ImageFont

if __package__:
    from .budget import Budget
    from .validate_storyboard import validate
else:
    from budget import Budget
    from validate_storyboard import validate

API_BASE = "https://bettertoken.ai/v1"

FPS = 30
WIDTH, HEIGHT = 1080, 1920
PAPER = (238, 230, 215)
INK = "#252321"
GRAPHITE = "#494743"
BURGUNDY = "#91382F"
SAFE_LEFT, SAFE_TOP = WIDTH // 10, HEIGHT // 10
SAFE_RIGHT, SAFE_BOTTOM = WIDTH - SAFE_LEFT, HEIGHT * 4 // 5
DEFAULT_MANIFEST = Path(__file__).with_name("episode_01.json")
STILL_IMAGES = {".png", ".jpg", ".jpeg", ".webp"}


def image_to_data_uri(path: str) -> str:
    mime, _ = mimetypes.guess_type(path)
    mime = mime or "image/png"
    raw = Path(path).read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def bettertoken_key():
    key = os.getenv("BETTERTOKEN_API_KEY", "").strip()
    if not key:
        from dotenv import dotenv_values

        config = dotenv_values(Path(__file__).with_name(".env"), encoding="utf-8-sig")
        key = (config.get("BETTERTOKEN_API_KEY") or config.get("bettertoken") or "").strip()
    if not key:
        raise RuntimeError("Задайте BETTERTOKEN_API_KEY в окружении или bettertoken в content/.env")
    return key


def generate_video_bettertoken(image_path: str, cfg: dict, budget: Budget) -> str:
    out_file = Path(cfg["out"])
    if out_file.exists():
        print(f"[CACHE] Использую уже скачанный файл: {out_file}")
        return str(out_file)

    import requests

    headers = {
        "Authorization": f"Bearer {bettertoken_key()}",
        "Content-Type": "application/json",
    }

    model = cfg["model"]
    payload = {
        "model": model,
        "operation": "image_to_video",
        "prompt": cfg["prompt"],
        "image_url": image_to_data_uri(image_path),
        "duration": {"mode": "fixed", "seconds": cfg.get("seconds", 5)},
        "output": {
            "format": "mp4",
            "aspect_ratio": "9:16",
        },
        "audio": {"mode": "off"},  # отключаем звук, чтобы не переплачивать
    }

    # У kling-v3 режим задаётся через provider_options, у остальных через output.resolution
    if model == "kling-v3":
        # Kling derives the aspect ratio from the supplied first frame.
        payload["output"].pop("aspect_ratio")
        payload["media"] = [{
            "id": "first", "type": "image", "role": "first_frame",
            "source": payload.pop("image_url"),
        }]
        payload["provider_options"] = {"kling": {"mode": "std"}}
    else:
        payload["output"]["resolution"] = "720p"

    def post(path, extra):
        resp = requests.post(API_BASE + path, headers={**headers, **extra}, json=payload, timeout=120)
        resp.raise_for_status()
        return resp.json()

    task_id = budget.submit(payload, post)
    # Опрос статуса (до 360 попыток с паузой 5 сек по документации BetterToken)
    for _ in range(360):
        time.sleep(5)
        st_resp = requests.get(f"{API_BASE}/videos/{task_id}", headers=headers, timeout=30)
        st_resp.raise_for_status()
        st_data = st_resp.json()
        budget.settle(task_id, st_data.get("billing"))
        status = st_data.get("status")
        if status == "completed":
            print(f"[API] Задача {task_id} завершена. Скачиваю MP4...")
            dl = requests.get(f"{API_BASE}/videos/{task_id}/content", headers=headers, stream=True, timeout=120)
            dl.raise_for_status()
            with dl, TemporaryDirectory(dir=out_file.parent) as temp:
                download = Path(temp) / "video.mp4"
                with download.open("wb") as f:
                    for chunk in dl.iter_content(chunk_size=65536):
                        f.write(chunk)
                if not any(t["codec_type"] == "video" for t in probe(download)["streams"]):
                    raise RuntimeError("В ответе BetterToken нет видео")
                download.replace(out_file)
            return str(out_file)
        if status in ("failed", "canceled"):
            raise RuntimeError(f"Ошибка генерации {task_id}: {st_data}")

    raise TimeoutError(f"Превышено время ожидания задачи {task_id}")


def draw_text(draw, text, font_path, size, bounds, color, *, centered=False):
    left, top, right, bottom = bounds
    for candidate in range(size, 23, -1):
        font = ImageFont.truetype(str(font_path), candidate)
        x0, y0, x1, y1 = draw.textbbox((0, 0), text, font=font)
        width, height = x1 - x0, y1 - y0
        if width <= right - left and height <= bottom - top:
            x = (left + right - width) // 2 if centered else left
            y = (top + bottom - height) // 2
            draw.text((x - x0, y - y0), text, font=font, fill=color)
            return
    raise ValueError(f"Текст не помещается в безопасную зону: {text}")


def stamp_image(text, font_path, angle, width=SAFE_RIGHT - SAFE_LEFT - 48):
    height = 96
    paper = Image.new("RGBA", (width, height), (*PAPER, 230))
    ink = Image.new("RGBA", paper.size)
    draw = ImageDraw.Draw(ink)
    draw.rectangle((0, 0, width - 1, height - 1), outline=BURGUNDY, width=6)
    draw.rectangle((10, 10, width - 11, height - 11), outline=BURGUNDY, width=2)
    draw_text(draw, text, font_path, 48, (25, 16, width - 25, height - 16), BURGUNDY, centered=True)
    rng = random.Random(42)
    alpha = ink.getchannel("A")
    alpha.putdata([int(a * 0.6) if a and rng.random() < 0.08 else a for a in alpha.getdata()])
    ink.putalpha(alpha)
    return Image.alpha_composite(paper, ink).rotate(angle, Image.Resampling.BICUBIC, expand=True)


def editorial_layer(scene, fonts):
    layer = Image.new("RGBA", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(layer)
    left, right = SAFE_LEFT, SAFE_RIGHT - 1
    if "end_card" in scene:
        card = scene["end_card"]
        draw.rectangle((0, 0, WIDTH - 1, HEIGHT - 1), fill=(*PAPER, 235))
        draw.rectangle((left, 270, right, 1497), outline=INK, width=4)
        draw.rectangle((left + 10, 280, right - 10, 1487), outline=INK, width=1)
        stamp = stamp_image(card["stamp"], fonts["mono"], -4)
        layer.alpha_composite(stamp, ((WIDTH - stamp.width) // 2, 470))
        draw_text(draw, card["brand"], fonts["serif"], 118, (left + 20, 750, right - 20, 910), INK, centered=True)
        draw.line((360, 940, 720, 940), fill=BURGUNDY, width=5)
        draw_text(draw, card["tagline"], fonts["serif"], 44, (left + 20, 963, right - 20, 1050), GRAPHITE, centered=True)
        draw_text(draw, card["url"], fonts["mono"], 36, (left + 20, 1250, right - 20, 1350), BURGUNDY, centered=True)
    elif "headline" in scene:
        top = SAFE_TOP + 4
        bottom = top + scene.get("headline_height", 152)
        if bottom > SAFE_BOTTOM or bottom - top < 38:
            raise ValueError("Проверьте высоту заголовка")
        text_only = scene.get("headline_text_only", False)
        if not text_only:
            draw.rectangle((left, top, right, bottom), fill=(*PAPER, 242))
            draw.line((left, top + 8, right, top + 8), fill=INK, width=4)
            draw.line((left, bottom - 10, right, bottom - 10), fill=INK, width=3)
        draw_text(draw, scene["headline"], fonts["serif"], 50,
                  (left + 20, top + 18, right - 20, bottom - 19), INK, centered=text_only)
    if "note" in scene:
        note = scene["note"]
        x0, y0, x1, y1 = note["bounds"]
        if not (SAFE_LEFT <= x0 < x1 <= SAFE_RIGHT and SAFE_TOP <= y0 < y1 <= SAFE_BOTTOM):
            raise ValueError("Записка за пределами безопасной зоны")
        draw_text(draw, note["text"], fonts["mono"], 45, note["bounds"], INK, centered=True)
    return layer


def write_steam(directory, frames):
    """Draw a repeating plume over a small, transparent area above the cup."""
    directory.mkdir()
    for frame in range(frames):
        seconds = frame / FPS
        mist = Image.new("L", (112, 160))
        draw = ImageDraw.Draw(mist)
        for strand in range(3):
            previous = (56, 153)
            for height in range(1, 151):
                rise = height / 150
                # A curl travels from the rim upwards, spreading as it cools.
                age = seconds - height / 82
                x = 56 + (strand - 1) * (5 + 12 * rise)
                x += (3 + 16 * rise) * math.sin(3.2 * age + strand * 0.8)
                x += 8 * rise * math.sin(5.3 * age + strand)
                point = (round(x), 153 - height)
                opacity = math.sin(math.pi * rise) ** 0.65
                alpha = int(opacity * (139 + 47 * math.sin(4 * age + strand)))
                draw.line((previous, point), fill=alpha, width=5 + int(13 * rise))
                previous = point
        plume = Image.new("RGBA", mist.size, (255, 246, 224))
        plume.putalpha(mist.filter(ImageFilter.GaussianBlur(3)))
        plume.save(directory / f"{frame:04d}.png")


def write_paper_motion(directory, frames, effect):
    """Animate only the printed area in the 1080 × 1920 composition."""
    directory.mkdir()
    x, y, width, height = effect["bounds"]
    if effect["kind"] == "clouds":
        mask = Image.new("L", (width, height))
        ImageDraw.Draw(mask).polygon([tuple(point) for point in effect["sky"]], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(1))
    for frame in range(frames):
        layer = Image.new("RGBA", (width, height))
        draw = ImageDraw.Draw(layer)
        if effect["kind"] == "clouds":
            for offset, level, speed in [(0, 27, 24), (94, 39, 17), (185, 21, 24)]:
                center = (offset + speed * frame / FPS) % (width + 100) - 50
                for dx, dy, radius in [(-23, 0, 9), (-9, -5, 14), (7, -2, 12), (21, 1, 8)]:
                    cx = center + dx
                    draw.ellipse((cx - radius, level + dy - radius, cx + radius, level + 6),
                                 fill=(255, 234, 194, 167))
            layer = Image.composite(layer.filter(ImageFilter.GaussianBlur(2)), Image.new("RGBA", layer.size), mask)
        else:
            progress = min(1, max(0, (frame / FPS - effect["start"]) / 0.85))
            if progress:
                draw.arc((8, 8, width - 9, height - 9), 158, 158 + 359 * progress,
                         fill=(133, 34, 26, 217), width=5)
        layer.save(directory / f"{frame:04d}.png")
    return x, y


def scene_source(scene, assets, allow_bettertoken, budget):
    src = assets / scene["file"]
    if allow_bettertoken and "ai_video" in scene:
        cfg = scene["ai_video"]
        output = assets / cfg["out"]
        output.parent.mkdir(parents=True, exist_ok=True)
        src = Path(generate_video_bettertoken(str(src), {**cfg, "out": str(output)}, budget))

    return src


def prepare_layers(index, scene, build, fonts):
    if "paper_motion" in scene:
        effect = scene["paper_motion"]
        x, y, width, height = effect["bounds"]
        if not (0 <= x < x + width <= WIDTH and 0 <= y < y + height <= HEIGHT):
            raise ValueError("Анимация бумаги выходит за границы кадра")
        if effect["kind"] == "clouds":
            if len(effect["sky"]) < 3:
                raise ValueError("Для облаков нужна маска неба")
        elif effect["kind"] == "circle":
            if not 0 <= effect["start"] < scene["frames"] / FPS:
                raise ValueError("Время появления пометки за пределами сцены")
        else:
            raise ValueError("Неизвестный вид анимации бумаги")
    if "steam_origin" in scene:
        x, y = scene["steam_origin"]
        if not (0 <= x <= WIDTH - 112 and 0 <= y <= HEIGHT - 160):
            raise ValueError("Область пара выходит за границы кадра")
    if any(key in scene for key in ("headline", "end_card", "note")):
        editorial_layer(scene, fonts).save(build / f"editorial_{index:02d}.png")
    if "stamp" not in scene:
        return None
    stamp = scene["stamp"]
    width = int(stamp.get("width", SAFE_RIGHT - SAFE_LEFT - 48))
    if not 50 < width <= SAFE_RIGHT - SAFE_LEFT:
        raise ValueError("Проверьте ширину штампа")
    image = stamp_image(stamp["text"], fonts["mono"], stamp.get("angle", -4), width)
    y = int(stamp.get("y", min(int(HEIGHT * .68), SAFE_BOTTOM - image.height)))
    x = int(stamp.get("x", (WIDTH - image.width) // 2))
    if not (SAFE_LEFT <= x <= SAFE_RIGHT - image.width and SAFE_TOP + 12 <= y <= SAFE_BOTTOM - image.height):
        raise ValueError(f"Штамп за пределами безопасной зоны: {stamp['text']}")
    image.save(build / f"stamp_{index:02d}.png")
    return x, y


def render_scene(index, scene, src, build, stamp_position):
    frames = scene["frames"]
    args = ["-i", str(src)]
    base = f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,crop={WIDTH}:{HEIGHT}"
    if src.suffix.lower() not in STILL_IMAGES:
        base += f",fps={FPS}"
    elif scene.get("motion", "none") == "none":
        # Scale once and repeat the decoded frame at the project frame rate.
        args = ["-framerate", str(FPS), *args]
        base += f",loop=loop=-1:size=1:start=0,setpts=N,fps={FPS}"
    else:
        progress = f"on/{max(1, frames - 1)}"
        motion = scene.get("motion", "none")
        zoom, x = {
            "zoom_in": (f"1+0.10*{progress}", "(iw-iw/zoom)/2"),
            "zoom_out": (f"1.08-0.08*{progress}", "(iw-iw/zoom)/2"),
            "pan_right": ("1.10", f"(iw-iw/zoom)*{progress}"),
        }[motion]
        base = (f"scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,"
                f"zoompan=z='{zoom}':x='{x}':y='(ih-ih/zoom)/2':d={frames}:s={WIDTH}x{HEIGHT}:fps={FPS}")

    filters = [f"[0:v]{base},setsar=1[v0]"]
    layer_count = 0
    if "steam_origin" in scene:
        steam_dir = build / f"steam_{index:02d}"
        write_steam(steam_dir, frames)
        x, y = scene["steam_origin"]
        args += ["-framerate", str(FPS), "-i", str(steam_dir / "%04d.png")]
        filters.append(f"[v0][1:v]overlay={int(x)}:{int(y)}:format=auto[v1]")
        layer_count += 1
    if "paper_motion" in scene:
        paper_dir = build / f"paper_{index:02d}"
        x, y = write_paper_motion(paper_dir, frames, scene["paper_motion"])
        args += ["-framerate", str(FPS), "-i", str(paper_dir / "%04d.png")]
        filters.append(f"[v{layer_count}][{layer_count + 1}:v]overlay={x}:{y}:format=auto[v{layer_count + 1}]")
        layer_count += 1
    layer = build / f"editorial_{index:02d}.png"
    if layer.is_file():
        args += ["-i", str(layer)]
        filters.append(f"[v{layer_count}][{layer_count + 1}:v]overlay=0:0:format=auto[v{layer_count + 1}]")
        layer_count += 1
    if stamp_position is not None:
        layer = build / f"stamp_{index:02d}.png"
        args += ["-i", str(layer)]
        hit = scene["stamp"]["frame"]
        x, y = stamp_position
        # Оттиск касается бумаги на кадре удара, затем слегка отскакивает.
        rebound = f"{y}-12*sin(PI*clip((t*{FPS}-{hit})/4,0,1))"
        filters.append(f"[v{layer_count}][{layer_count + 1}:v]overlay={x}:y='{rebound}':"
                       f"enable='gte(t,({hit}-0.5)/{FPS})':format=auto[v{layer_count + 1}]")
        layer_count += 1
    filters.append(f"[v{layer_count}]format=yuv420p[out]")
    out = build / f"clip_{index:02d}.mp4"
    ffmpeg(*args, "-filter_complex", ";".join(filters), "-map", "[out]", "-an",
           "-frames:v", str(frames), "-c:v", "libx264", "-preset", "fast", "-crf", "18", str(out))
    return out


def ffmpeg(*args, cwd=None):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *args],
                   cwd=cwd, check=True)


def probe(path):
    return json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path),
    ]))


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def scene_clip(index, scene, src, build, stamp_position):
    # Hash the actual overlays so a font or title change affects only the scenes using it.
    ingredients = {
        "renderer": 2, "paper_motion": scene.get("paper_motion"), "size": [WIDTH, HEIGHT], "fps": FPS, "frames": scene["frames"],
        "source": checksum(src), "extension": src.suffix.lower(),
        "motion": scene.get("motion", "none"), "steam": scene.get("steam_origin"),
        "stamp_position": stamp_position, "hit": scene.get("stamp", {}).get("frame"),
    }
    for kind in ("editorial", "stamp"):
        layer = build / f"{kind}_{index:02d}.png"
        if layer.is_file():
            ingredients[kind] = checksum(layer)
    key = hashlib.sha256(json.dumps(ingredients, sort_keys=True).encode()).hexdigest()
    cache = build.parent / ".faktops-cache"
    cache.mkdir(exist_ok=True)
    cached = cache / f"{key}.mp4"
    digest = cache / f"{key}.sha256"
    clip = build / f"clip_{index:02d}.mp4"
    if cached.is_file() and digest.is_file():
        shutil.copyfile(cached, clip)
        if checksum(clip).encode() == digest.read_bytes():
            print(f"Из кэша — {scene['file']}", flush=True)
            return clip

    print(f"Монтаж — {scene['file']}", flush=True)
    render_scene(index, scene, src, build, stamp_position)
    track = probe(clip)["streams"][0]
    if (int(track.get("nb_frames", 0)) != scene["frames"]
            or (track["width"], track["height"]) != (WIDTH, HEIGHT)
            or Fraction(track["avg_frame_rate"]) != FPS):
        raise ValueError(f"Параметры сцены расходятся с раскадровкой: {scene['file']}")
    staged = build / "cached.mp4"
    shutil.copyfile(clip, staged)
    signature = build / "cached.sha256"
    signature.write_text(checksum(clip), encoding="ascii")
    staged.replace(cached)
    signature.replace(digest)
    return clip


def prepare_voice(source, target, total_frames):
    trim_edges = ("silenceremove=start_periods=1:start_duration=0.025:"
                  "start_threshold=-48dB:start_silence=0.1")
    ffmpeg("-i", str(source), "-map", "0:a:0", "-af",
           f"{trim_edges},areverse,{trim_edges},areverse", "-ar", "48000", "-ac", "2", str(target))
    with wave.open(str(target), "rb") as voice:
        samples = voice.getnframes()
    if not samples:
        raise ValueError(f"В записи не обнаружена озвучка: {source}")
    budget = total_frames * (48000 // FPS)
    if samples > budget * 1.10:
        raise ValueError(f"Озвучка после подрезки длится {samples / 48000:.2f} с. "
                         f"Для монтажа отведено {budget / 48000:.2f} с: {source}")
    return max(1.0, samples / budget)


def resolve_effect(assets, filename, sources, fetch_sfx):
    path = assets / filename
    if path.is_file():
        return path
    if fetch_sfx and filename in sources:
        if __package__:
            from .freesound import fetch_preview
        else:
            from freesound import fetch_preview
        fetch_preview(sources[filename], path)
        return path
    alternate = path.with_suffix(".wav" if path.suffix == ".mp3" else ".mp3")
    return alternate if alternate.is_file() else path


def effect_filter(index, frame, volume, trim_start):
    filters = ["aformat=sample_rates=48000:channel_layouts=stereo"]
    if trim_start:
        filters.extend(["silenceremove=start_periods=1:start_threshold=-40dB", "asetpts=PTS-STARTPTS"])
    delay = frame * (48000 // FPS)
    filters.extend([f"adelay={delay}S:all=1", f"volume={volume}"])
    return f"[{index}:a:0]{','.join(filters)}[sfx{index}]"


def scene_frames(scene):
    if not isinstance(scene, dict) or type(scene.get("frames")) is not int or scene["frames"] < 1:
        raise ValueError("Для каждой сцены задайте положительное целое число кадров в frames")
    return scene["frames"]


def render(manifest, assets, output, allow_bettertoken=False, fetch_sfx=False, *,
           check_only=False, voice_window=None, without_narration=False, budget_rub=0):
    assets = assets.resolve()
    budget = Budget(assets, budget_rub)
    output = output.absolute()
    scenes = manifest["scenes"]
    if not scenes:
        raise ValueError("В раскадровке нет сцен")
    fonts = {role: assets / manifest["fonts"][role] for role in ("serif", "mono")}
    voice = None if without_narration else assets / manifest["voiceover"]
    inputs = [*fonts.values(), *(assets / s["file"] for s in scenes)]
    if voice is not None:
        inputs.append(voice)
    missing = [path for path in inputs if not path.is_file()]
    if missing:
        raise ValueError("Отсутствуют исходники:\n" + "\n".join(map(str, missing)))
    for font in fonts.values():
        ImageFont.truetype(str(font), 48)

    effects = []
    total_frames = 0
    for scene in scenes:
        if scene.get("motion", "none") not in {"none", "zoom_in", "zoom_out", "pan_right"}:
            raise ValueError(f"Неизвестный тип движения: {scene['motion']}")
        frames = scene_frames(scene)
        scene_effects = list(scene.get("sfx", []))
        if "stamp" in scene:
            stamp = scene["stamp"]
            if type(stamp["frame"]) is not int or not 0 <= stamp["frame"] < frames:
                raise ValueError(f"Штамп за пределами сцены: {scene['file']}")
            if "sfx" in stamp:
                scene_effects.append({"trim_start": True, **stamp["sfx"], "frame": stamp["frame"]})
        for effect in scene_effects:
            volume = effect["volume"]
            if type(volume) not in (int, float) or not math.isfinite(volume) or volume < 0:
                raise ValueError(f"Некорректная громкость: {effect['file']}")
            frame = effect.get("frame", 0)
            if type(frame) is not int or not 0 <= frame < frames:
                raise ValueError(f"Звуковой эффект за пределами сцены: {effect['file']}")
            effects.append((effect, total_frames + frame))
        total_frames += frames

    duration = total_frames / FPS
    if not check_only:
        output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="faktops-", dir=None if check_only else output.parent) as temporary:
        build = Path(temporary)
        prepared_voice = build / "narration.wav"
        voice_frames = voice_window[1] if voice_window else total_frames
        tempo = prepare_voice(voice, prepared_voice, voice_frames) if voice is not None else 1.0
        positions = []
        for index, scene in enumerate(scenes):
            path = assets / scene["file"]
            if path.suffix.lower() in STILL_IMAGES:
                with Image.open(path) as image:
                    image.load()
            else:
                track = next((s for s in probe(path)["streams"] if s["codec_type"] == "video"), None)
                if not track:
                    raise ValueError(f"Нет видеодорожки: {path}")
                if track.get("duration") and float(track["duration"]) * FPS < scene["frames"] - 0.5:
                    raise ValueError(f"Видеофайл короче сцены из {scene['frames']} кадров: {path}")
            positions.append(prepare_layers(index, scene, build, fonts))
        sources = manifest.get("freesound", {})
        files = {name: resolve_effect(assets, name, sources, fetch_sfx and not check_only)
                 for name in dict.fromkeys(effect["file"] for effect, _ in effects)}
        for file in files.values():
            if not file.is_file():
                print(f"Пропущен звуковой эффект: {file}", flush=True)
            elif not any(track["codec_type"] == "audio" for track in probe(file)["streams"]):
                raise ValueError(f"Нет звуковой дорожки: {file}")
        inputs.extend(files.values())
        if manifest.get("subtitles"):
            inputs.append(assets / manifest["subtitles"])
        if output.resolve() in {path.resolve() for path in inputs}:
            raise ValueError("Выходной файл совпадает с исходником")
        if check_only:
            narration = "Без диктора." if voice is None else f"Темп речи ×{tempo:.3f}."
            print(f"Проверено сцен: {len(scenes)}, {total_frames} кадров, {duration:g} с. {narration}")
            return
        clips = []
        for index, scene in enumerate(scenes):
            src = scene_source(scene, assets, allow_bettertoken, budget)
            clips.append(scene_clip(index, scene, src, build, positions[index]))
        concat = build / "concat.txt"
        concat.write_text("".join(f"file '{clip.name}'\n" for clip in clips), encoding="utf-8")
        inputs = ["-f", "concat", "-safe", "1", "-i", concat.name]
        audio_format = "aformat=sample_rates=48000:channel_layouts=stereo"
        if voice is None:
            inputs += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            speech = [audio_format]
        else:
            inputs += ["-i", str(prepared_voice)]
            speech = [f"atempo={tempo:.8f}", "loudnorm=I=-14:TP=-1.5:LRA=11", audio_format, "apad"]
            if voice_window:
                start = voice_window[0] * (48000 // FPS)
                speech.extend([f"atrim=start_sample={start}", "asetpts=PTS-STARTPTS"])
        filters = [f"[1:a:0]{','.join(speech)}[voice]"]
        labels = ["[voice]"]
        for effect, frame in effects:
            file = files[effect["file"]]
            if not file.is_file():
                continue
            index = len(labels) + 1
            inputs += ["-i", str(file)]
            filters.append(effect_filter(index, frame, effect["volume"], effect.get("trim_start", False)))
            labels.append(f"[sfx{index}]")
        filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0,"
                       "alimiter=limit=0.95:level=0:latency=1[aout]")
        video = []
        if manifest.get("subtitles"):
            subs = assets / manifest["subtitles"]
            if subs.is_file():
                shutil.copyfile(subs, build / "subs.ass")
                video.append("ass=subs.ass")
        result = build / "final.mp4"
        video_args = ["-c:v", "copy"]
        if video:
            video_args = ["-vf", ",".join(video), "-c:v", "libx264", "-preset", "fast", "-crf", "18"]
        ffmpeg(*inputs, "-filter_complex", ";".join(filters), *video_args,
               "-map", "0:v", "-map", "[aout]", "-t", f"{duration:.9f}",
               "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
               result.name, cwd=build)
        streams = {stream["codec_type"]: stream for stream in probe(result)["streams"]}
        track = streams["video"]
        if ((track["width"], track["height"]) != (WIDTH, HEIGHT) or Fraction(track["avg_frame_rate"]) != FPS
                or int(track["nb_frames"]) != total_frames or "audio" not in streams
                or abs(float(streams["audio"]["duration"]) - duration) > 1 / FPS):
            raise ValueError("Параметры итогового файла расходятся с раскадровкой")
        result.replace(output)
    print(f"Готово: {output} ({duration:g} с, {total_frames} кадров)")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Собрать ролик FaktOps из локальных материалов")
    parser.add_argument("--manifest", type=Path, help="раскадровка выпуска")
    parser.add_argument("--storyboard", type=Path, help="проверить метаданные композиции по монтажному манифесту")
    parser.add_argument("--assets", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check", action="store_true", help="проверить локальные материалы до монтажа")
    parser.add_argument("--scene", type=int, help="номер сцены для отдельного просмотра")
    parser.add_argument("--image", type=Path, help="заменить иллюстрацию выбранной сцены")
    narration = parser.add_mutually_exclusive_group()
    narration.add_argument("--voiceover", type=Path, help="запись голоса для выбранной сцены или выпуска")
    narration.add_argument("--without-narration", action="store_true", help="собрать просмотр со звуковыми эффектами до записи диктора")
    parser.add_argument("--fetch-sfx", action="store_true", help="скачать недостающие CC0 MP3 из Freesound")
    parser.add_argument("--budget-rub", default="0")
    parser.add_argument("--allow-bettertoken", action="store_true", help="разрешить генерацию сцен с ai_video")
    args = parser.parse_args(argv)
    try:
        local = args.assets / "manifest.json"
        manifest_path = args.manifest or (local if local.is_file() else DEFAULT_MANIFEST)
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        voice_window = None
        output = args.output or Path("final_faktops_01.mp4")
        if not isinstance(manifest, dict) or not isinstance(manifest.get("scenes"), list):
            raise ValueError("В раскадровке нужен список scenes")
        lengths = [scene_frames(item) for item in manifest["scenes"]]
        if args.storyboard:
            storyboard = json.loads(args.storyboard.read_text(encoding="utf-8"))
            errors, warnings = validate(storyboard)
            for warning in warnings:
                print(f"Раскадровка: {warning}", flush=True)
            if errors:
                raise ValueError("Раскадровка: " + "\n".join(errors))
            expected = [(s["file"], s["frames"]) for s in storyboard["scenes"]]
            actual = [(s["file"], frames) for s, frames in zip(manifest["scenes"], lengths)]
            if storyboard.get("fps") != FPS or expected != actual:
                raise ValueError("Частота кадров, порядок или длительность сцен расходятся с раскадровкой")
        for item in manifest["scenes"]:
            video = item.get("ai_video", {})
            if not isinstance(video, dict):
                raise ValueError("Параметры ai_video должны быть объектом")
            for name in (item.get("file"), video.get("out")):
                if name and output.resolve() == (args.assets / name).resolve():
                    raise ValueError("Выходной файл совпадает с исходником сцены")
        if args.scene is not None:
            if not 1 <= args.scene <= len(manifest["scenes"]):
                raise ValueError(f"Нет сцены с номером {args.scene}")
            scenes = manifest["scenes"]
            scene = scenes[args.scene - 1]
            output = args.output or Path(f"scene_{args.scene:02d}.mp4")
            recording = scene.get("voiceover", f"voice{args.scene}.wav")
            if "voiceover" in scene or (args.assets / recording).is_file():
                manifest["voiceover"] = recording
            elif not args.voiceover and not args.without_narration:
                start = sum(lengths[:args.scene - 1])
                voice_window = (start, sum(lengths))
                print(f"Реплика из общей дорожки с {start / FPS:g} с")
            manifest["scenes"] = [scene]
            manifest.pop("subtitles", None)
            if args.image:
                scene["file"] = str(args.image.resolve())
        elif args.image:
            raise ValueError("Для замены иллюстрации укажите --scene")
        if args.voiceover:
            manifest["voiceover"] = str(args.voiceover.resolve())
        if output.suffix.lower() != ".mp4":
            raise ValueError("Для результата нужен путь с расширением .mp4")
        if output.resolve() == manifest_path.resolve():
            raise ValueError("Выходной файл совпадает с раскадровкой")
        render(manifest, args.assets, output, args.allow_bettertoken, args.fetch_sfx,
               check_only=args.check, budget_rub=args.budget_rub, voice_window=voice_window, without_narration=args.without_narration)
    except (OSError, KeyError, ValueError, TypeError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"conveyer: {exc}\n")


if __name__ == "__main__":
    main()
