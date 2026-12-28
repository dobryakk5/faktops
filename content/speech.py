"""Offline speech alignment. Keep the script spelling and retain the raw recognition."""
import difflib
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

from .conveyer import checksum

RATE = 48000


def transcribe(source, folder, model):
    weights = Path.home() / ".cache/whisper" / (model + ".pt")
    path = folder / f"{checksum(source)}-{model}.json"
    if not path.exists():
        if not weights.is_file():
            raise ValueError(f"Нет локальной модели Whisper {weights}")
        subprocess.run([sys.executable, "-m", "whisper", str(source), "--model", str(weights),
                        "--language", "ru", "--word_timestamps", "True", "--output_format", "json",
                        "--output_dir", str(folder), "--fp16", "False", "--threads", "4",
                        "--verbose", "False"], check=True)
        (folder / (source.stem + ".json")).replace(path)
    return [w for s in json.loads(path.read_text())["segments"] for w in s["words"]]


def normalize(text):
    return re.sub(r"[^а-яa-z0-9]", "", text.lower().replace("ё", "е")).replace("crm", "срм")


def align(scenes, heard):
    words = [word for scene in scenes for word in scene["narration"].split()]
    want = [normalize(w) for w in words]
    got = [normalize(w["word"]) for w in heard]
    matcher = difflib.SequenceMatcher(None, want, got, autojunk=False)
    if matcher.ratio() < .65:
        raise ValueError("Запись расходится со сценарием. Проверьте текст и дубли")
    mapped = []
    for tag, a, b, i, j in matcher.get_opcodes():
        if tag == 'insert':
            if a not in (0, len(want)) and j-i > 2:
                raise ValueError(f"Лишняя речь около {heard[i]['start']} с")
            continue
        if tag == 'delete' and b-a > 1:
            raise ValueError(f"Пропущены слова после {a} позиции")
        for k in range(a,b):
            idx = min(len(heard)-1, i + (k-a)*(j-i)//(b-a))
            last = min(len(heard)-1, max(idx, i + (k-a+1)*(j-i)//(b-a)-1))
            mapped.append(dict(word=words[k], start=heard[idx]["start"], end=heard[last]["end"],
                               review=tag != 'equal'))
    return mapped


def prepare_voice(source, scenes, folder, model, fps):
    import numpy as np
    heard = transcribe(source, folder, model)
    mapped = align(scenes, heard)
    raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(source),"-vn","-af",
                                   "highpass=f=78,afftdn=nr=7:nf=-46","-ac","1","-ar",str(RATE),
                                   "-f","f32le","-"])
    samples = np.frombuffer(raw, dtype="<f4")
    # Refine Whisper boundaries against voiced 20 ms windows, particularly after long pauses.
    blocks = samples[:len(samples)//960*960].reshape(-1,960)
    rms = np.sqrt(np.mean(blocks**2, axis=1))
    active = np.where(rms > max(.001, np.percentile(rms,95)*.085))[0] / 50
    if not active.size:
        raise ValueError("В записи нет слышимой речи")
    cuts, pieces, captions = [], [], []
    offset = pos = 0
    for i, scene in enumerate(scenes):
        size = len(scene["narration"].split())
        part = mapped[pos:pos+size]
        pos += size
        if sum(w["review"] for w in part) > size*.5:
            raise ValueError(f"Проверьте реплику {i+1}, много несовпадений")
        lo = part[0]["start"]
        hi = part[-1]["end"]
        lo = max(cuts[-1]["end"] if cuts else 0,lo-.25)
        if pos == len(mapped):
            hi += .65
        region = active[(active >= lo) & (active < hi)]
        if not region.size:
            raise ValueError(f"Не слышна реплика {i+1}")
        start = max(0, region[0]-.15)
        end = min(len(samples)/RATE,region[-1]+.20)
        if cuts and start < cuts[-1]["end"]:
            start = cuts[-1]["end"]
        if pos < len(mapped):
            end = min(end, (hi+mapped[pos]["start"])/2)
        if end-start < .3:
            raise ValueError(f"Слишком короткая реплика {i+1}")
        clip = samples[round(start*RATE):round(end*RATE)].copy()
        fade = np.linspace(0,1,960)
        clip[:960] *= fade
        clip[-960:] *= fade[::-1]
        frames = max(round(fps*1.6), round((end-start+.19)*fps))
        target = round((offset+frames)*RATE/fps)-round(offset*RATE/fps)
        pieces.append(np.pad(clip,(0,target-len(clip))))
        cuts.append(dict(scene=scene["id"], start=float(start),end=float(end),frame=offset,frames=frames))
        for word in part:
            onset = active[(active >= word["start"]) & (active < word["end"])]
            if onset.size and onset[0]-word["start"] > .15:
                word["start"] = float(onset[0])
            word["frame"] = offset + max(0,round((word["start"]-start)*fps))
        # Prefer short groups. Merge very short words into their neighbours.
        groups = []
        for k, word in enumerate(part):
            prev = part[k-1]["word"]
            split = prev.endswith((".", "!", "?", ",")) or (
                k and len(groups[-1][1]) >= 2 and len(prev) > 2 and
                (len(groups[-1][1]) >= 3 or len(word["word"]) > 2 or
                 normalize(word["word"]) in {"в","у","с","и","не"}))
            if k == 0 or (split and word["frame"]-groups[-1][0] >= fps*.46
                          and offset+frames-word["frame"] >= fps*.48):
                groups.append([word["frame"], []])
            groups[-1][1].append(word["word"])
        groups[0][0] = offset
        offset += frames
        for (a, text), (b, _) in zip(groups, groups[1:]+[[offset,[]]]):
            captions.append([a,b," ".join(text)])
    with wave.open(str(folder/"speech.wav"),"wb") as file:
        file.setparams((1,2,RATE,0,"NONE",""))
        file.writeframes((np.clip(np.concatenate(pieces),-1,1)*32767).astype("<i2").tobytes())
    (folder/"alignment.json").write_text(json.dumps(dict(words=mapped,cuts=cuts),ensure_ascii=False,indent=2))
    print("Сверить по записи:", ", ".join(w["word"] for w in mapped if w["review"]) or "нет расхождений")
    return cuts,captions
