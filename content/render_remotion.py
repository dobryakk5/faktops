"""Stage a FaktOps timeline in the pinned montage template and render it locally."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image

from .conveyer import probe
from .direction import direct

ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / ".local/montage-template"


def prepare(manifest, assets):
    project = json.loads(manifest.read_text())
    fps = project["fps"]
    files = [project["audio"], *project["fonts"].values()]
    frames = 0
    for scene in project["scenes"]:
        clip = assets / scene["file"]
        if scene["frames"] <= 0 or scene.get("trim", 0) < 0:
            raise ValueError(f"Проверьте границы клипа {clip}")
        if scene.get("still"):
            with Image.open(clip) as image:
                image.verify()
        else:
            stream = next(s for s in probe(clip)["streams"] if s["codec_type"] == "video")
            if float(stream["duration"]) * fps + 0.5 < scene["trim"] + scene["frames"]:
                raise ValueError(f"Клип слишком короткий: {clip}")
        if scene.get("sound"):
            files.append(scene["sound"])
        report = scene.get("report")
        if report and "promised" in report:
            report["title"] = "ОБРАТНЫЕ ЗВОНКИ"
            report["rows"] = [
                ["Обещали перезвонить", report["promised"]],
                ["Перезвонили", report["called"]],
                ["Ждут звонка", report["promised"] - report["called"]],
            ]
        frames += scene["frames"]
        files.append(scene["file"])
    if any(not 0 <= start < end <= frames for start, end, _ in project["captions"]):
        raise ValueError("Субтитры выходят за границы ролика")
    legacy = {"FaktOps-001-v3", "FaktOps-001-v4", "FaktOps-002-v1", "FaktOps-002-v2"}
    if project["id"] not in legacy and not project.get("direction"):
        raise ValueError("Для нового выпуска требуется direction. Используйте python3 -m content produce")
    direct(project)
    public = TEMPLATE / "public/projects/faktops"
    for name in files:
        source = (assets / name).resolve()
        if not source.is_relative_to(assets.resolve()) or Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError(f"Недопустимый путь {name}")
        target = public / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    subprocess.run(["node", "scripts/ensure-generated.cjs"], cwd=TEMPLATE, check=True)
    local = TEMPLATE / "src/local"
    for component in ("Local.tsx", "Motion.tsx"):
        shutil.copyfile(ROOT / "remotion" / component, local / component)
    (local / "timeline.json").write_text(json.dumps(project, ensure_ascii=False, indent=2))
    return project["id"], frames, fps


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets", type=Path, default=ROOT / ".local/episode-01-archive")
    parser.add_argument("--manifest", type=Path, default=ROOT / "episodes/001_missing_clients/remotion-v4.json")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--studio", action="store_true")
    mode.add_argument("--prepare", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    composition, frames, fps = prepare(args.manifest, args.assets)
    cli = str(TEMPLATE / "node_modules/.bin/remotion")
    if args.prepare:
        return
    if args.studio:
        subprocess.run([cli, "studio", "src/index.ts", "--no-open"], cwd=TEMPLATE, check=True)
        return
    output = (args.output or args.assets / f"{composition}.mp4").resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        result = Path(temp) / "render.mp4"
        subprocess.run([cli, "render", "src/index.ts", composition, str(result),
                        "--concurrency=3", "--codec=h264", "--crf=17", "--audio-bitrate=192k",
                        "--pixel-format=yuv420p", "--log=warn"], cwd=TEMPLATE, check=True)
        tracks = {s["codec_type"]: s for s in probe(result)["streams"]}
        video = tracks["video"]
        if (video["width"], video["height"], int(video["nb_frames"])) != (1080, 1920, frames):
            raise ValueError("Проверьте разрешение и длину видео")
        duration = frames / fps
        if abs(float(tracks["audio"]["duration"]) - duration) > 0.01:
            # AAC encoding may add padding, or stop at the last sound cue.
            aligned = Path(temp) / "aligned.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(result),
                            "-c:v", "copy", "-af", "apad", "-t", str(duration),
                            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                            str(aligned)], check=True)
            result = aligned
            tracks = {s["codec_type"]: s for s in probe(result)["streams"]}
        if abs(float(tracks["audio"]["duration"]) - duration) > 1 / fps:
            raise ValueError("Проверьте длину звуковой дорожки")
        result.replace(output)
    print(output)


if __name__ == "__main__":
    main()
