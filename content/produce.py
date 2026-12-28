"""Resumable production from a storyboard and local artwork to an edited MP4."""
import fcntl
import json
import math
import re
import subprocess
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageFont

from .budget import Budget, InsufficientBudget
from .conveyer import API_BASE, bettertoken_key, generate_video_bettertoken, probe
from .direction import direct, plan_shot
from .speech import prepare_voice

ROOT = Path(__file__).parent
FONTS = {"serif":"fonts/PTSerif-Bold.ttf", "mono":"fonts/JetBrainsMono-Bold.ttf"}


def arguments(parser):
    parser.add_argument("storyboard", type=Path)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--voice", type=Path)
    parser.add_argument("--music", type=Path)
    parser.add_argument("--model", default="base", choices=["base","small"])
    parser.add_argument("--budget-rub", default="0")
    parser.add_argument("--allow-bettertoken", action="store_true")
    parser.add_argument("--prepare", action="store_true", help="Подготовить монтаж без заказов и экспорта")


def local(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root) or path == root:
        raise ValueError(f"Файл за пределами папки выпуска: {name}")
    return path


def mix(folder, duration, music):
    cmd = ["ffmpeg","-v","error","-y","-i",str(folder/"speech.wav")]
    voice = "acompressor=threshold=0.1:ratio=2.3:attack=8:release=100,loudnorm=I=-16:TP=-2:LRA=7,aresample=48000,pan=stereo|c0=c0|c1=c0"
    if music:
        cmd += ["-stream_loop","-1","-i",str(music)]
        voice = (f"[0:a]{voice}[v];[1:a]atrim=duration={duration},"
                 f"loudnorm=I=-29:TP=-9:LRA=7,aresample=48000,afade=t=out:st={duration-.55}:d=0.55[m];"
                 "[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.86:level=false:latency=true")
    subprocess.run(cmd+["-filter_complex",voice,"-t",str(duration),"-ar","48000",str(folder/"mix.wav")],check=True)


def fit(clip, root, shot, fps, index):
    stream = next((t for t in probe(clip)["streams"] if t["codec_type"] == "video"),None)
    if not stream:
        raise ValueError(f"Нет видеодорожки {clip}")
    need = shot["frames"]/fps
    length = float(stream["duration"])
    if length < need:
        dest = root/"auto"/f"fit-{index}.mp4"
        if dest == clip:
            raise ValueError("Исходник совпадает с временным видео")
        subprocess.run(["ffmpeg","-v","error","-y","-i",str(clip),"-an","-vf",
                        f"setpts={need/length}*(PTS-STARTPTS),fps={fps},tpad=stop_mode=clone:stop_duration=0.2",
                        "-frames:v",str(shot["frames"]),"-c:v","libx264","-preset","fast","-crf","16",str(dest)],check=True)
        clip = dest
    shot.update(file=str(clip.relative_to(root)),still=False)


def billing(task_id):
    import requests
    r = requests.get(f"{API_BASE}/videos/{task_id}", timeout=30,
                     headers={"Authorization": "Bearer " + bettertoken_key()})
    r.raise_for_status()
    return r.json().get("billing")


def review(project, root):
    video = root / (project["id"]+".mp4")
    starts = []
    offset = 0
    for shot in project["scenes"]:
        starts.append(offset + shot["frames"]*3//4)
        offset += shot["frames"]
    selection = "+".join(f"eq(n,{n})" for n in starts)
    rows = math.ceil(len(starts)/3)
    subprocess.run(["ffmpeg","-v","error","-xerror","-y","-i",str(video),"-vf",
                    f"select='{selection}',scale=216:384,tile=3x{rows}","-frames:v","1",
                    str(root/"auto/check.png")],check=True)
    print("Контрольный лист:",root/"auto/check.png")


def subtitles(captions, fps):
    def stamp(frame):
        seconds, ms = divmod(round(frame*1000/fps),1000)
        minutes, seconds = divmod(seconds,60)
        return f"{minutes//60:02}:{minutes%60:02}:{seconds:02},{ms:03}"
    return "".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n\n"
                   for i,(a,b,text) in enumerate(captions,1))


def check_story_clips(board, clips):
    """Prevent a missing performance from silently becoming a still in the export."""
    if board.get("motion_profile") != "story":
        return
    missing = [clip.name for scene, clip in zip(board["scenes"], clips)
               if scene["character"] != "none" and not clip.is_file()]
    if missing:
        raise ValueError("Нет видео для действия героя: " + ", ".join(missing))


def produce(args):
    from .validate_storyboard import validate
    board = json.loads(args.storyboard.read_text())
    errors, warnings = validate(board,json.loads((ROOT/"episodes/index.json").read_text()), ROOT)
    for warning in warnings:
        print(warning)
    if errors:
        raise ValueError("\n".join(errors))
    scenes = board["scenes"]
    fps = board.get("fps",30)
    if fps != 30 or not all(s.get("narration","").strip() and s.get("headline","").strip() for s in scenes):
        raise ValueError("Нужны 30 fps, narration и headline в каждой сцене")
    root = args.assets.resolve()
    folder = root/"auto"
    folder.mkdir(parents=True,exist_ok=True)
    (folder/"narration.txt").write_text("\n\n".join(s["narration"] for s in scenes))
    if not args.voice:
        print("Текст готов. Для продолжения добавьте --voice:",folder/"narration.txt")
        return
    budget = Budget(root,args.budget_rub)
    for name in FONTS.values():
        target = local(root,name)
        font = ROOT/".local/episode-02"/name
        if not target.exists() and font.is_file():
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(font,target)
        ImageFont.truetype(str(target),45)
    for scene in scenes:
        image = local(root,scene["file"])
        with Image.open(image) as im:
            im.verify()
    cuts, captions = prepare_voice(args.voice,scenes,folder,args.model,fps)
    (folder/"captions.srt").write_text(subtitles(captions,fps))
    total = sum(c["frames"] for c in cuts)
    mix(folder,total/fps,args.music)
    ident = re.sub("[^a-zA-Z0-9-]", "-",board["episode_id"])
    project = dict(id=f"FaktOps-{ident}-auto",fps=fps,fonts=FONTS,audio="auto/mix.wav",
                   captionSize=45,captions=captions,scenes=[],direction=[])
    for s, cut in zip(scenes,cuts):
        shot = dict(file=s["file"],frames=cut["frames"],trim=0,headline=s["headline"],still=True)
        project["scenes"].append(shot)
        project["direction"].append(plan_shot(s,shot,fps))
    direct(project)
    # Validate all destinations before the first billable request.
    clips = [local(root,s.get("clip",f"scene{s['id']}.mp4")) for s in scenes]
    if any(p.suffix.lower() != ".mp4" for p in clips) or len(set(clips)) != len(clips):
        raise ValueError("Для каждой сцены нужен отдельный путь MP4")
    paid = args.allow_bettertoken and not args.prepare and budget.limit > 0
    if paid:
        budget.refresh(billing)
    for clip,s,shot,cue in zip(clips,scenes,project["scenes"],project["direction"]):
        if not clip.exists() and paid:
            clip.parent.mkdir(parents=True,exist_ok=True)
            prompt = s.get("video_prompt") or ("Preserve the illustration and character, static camera, no text. "
                                               +s["action"].replace("_"," ")+", "+s["emotion"])
            cfg = dict(out=str(clip),model="kling-v3",prompt=prompt,
                       seconds=max(3,min(15,math.ceil(shot["frames"]/fps))))
            try:
                generate_video_bettertoken(str(root/s["file"]),cfg,budget)
            except InsufficientBudget as exc:
                print(exc)
        if clip.is_file():
            fit(clip,root,shot,fps,s["id"])
            cue["assets"] = [shot["file"]]
        else:
            print("Локальная иллюстрация вместо клипа:",shot["file"])
        shot.pop("motion",None)
    if paid:
        budget.refresh(billing)
    print(budget.summary(),flush=True)
    if not args.prepare:
        check_story_clips(board, clips)
    path = folder/"manifest.json"
    path.write_text(json.dumps(project,ensure_ascii=False,indent=2))
    cmd = [sys.executable,"-m","content.render_remotion","--manifest",str(path),"--assets",str(root)]
    subprocess.run(cmd+(["--prepare"] if args.prepare else []),check=True)
    if not args.prepare:
        review(project,root)


def run(args):
    # Studio has a single staging area, shared across episodes.
    (ROOT/".local").mkdir(exist_ok=True)
    with (ROOT/".local/produce.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        produce(args)
