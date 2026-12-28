"""Compile a per-shot editorial plan against the installed montage profile."""
import json
from pathlib import Path

PROFILE = Path(__file__).parent / ".local/montage-template/motion-direction.json"
ACTIONS = {
    "reaction": ("cut",),
    "stamp": ("cut", "stamp"),
    "dispatch": ("cut", "letter", "send", "check", "status"),
    "compare": ("cut", "paper", "first", "second", "link", "difference", "stamp", "mark"),
    "folder": ("cut", "letter", "open", "stack", "count", "close"),
}


def direct(project, profile=PROFILE):
    plan = project.get("direction")
    if plan is None:
        return
    rules = json.loads(profile.read_text())
    fps = project["fps"]
    shots = project["scenes"]
    if len(plan) != len(shots):
        raise ValueError("Для каждой сцены нужен один режиссёрский план")
    start = 0
    for i, (shot, cue) in enumerate(zip(shots, plan), 1):
        end = start + shot["frames"]
        phrase = " ".join(t for a, b, t in project["captions"] if a < end and b > start)
        start = end
        error = f"Сцена {i}: "
        if any(not cue.get(k) for k in rules["scenePlanRequired"]) or cue["spokenPhrase"] not in phrase:
            raise ValueError(error + "неполный план или реплика расходится с субтитрами")
        if shot["file"] not in cue["assets"]:
            raise ValueError(error + "исходник не совпадает с режиссёрским планом")
        action = cue["action"]
        keys = ACTIONS.get(action)
        if not keys or set(cue["beats"]) != set(keys):
            raise ValueError(error + "проверьте действия и их метки")
        ticks = [round(cue["beats"][k] * fps) for k in keys]
        if not 0 <= ticks[0] or ticks[-1] >= shot["frames"] or any(
                b <= a for a, b in zip(ticks, ticks[1:])):
            raise ValueError(error + "нарушены границы или порядок действий")
        if action in ("compare", "dispatch", "folder"):
            low, high = rules["beatSpacingSeconds"]
            for a, b in zip(ticks[1:], ticks[2:]):
                if not round(low * fps) <= b - a <= round(min(high, .8) * fps):
                    raise ValueError(error + "нарушен ритм объяснения")
        if not 1 <= cue["scale"] <= 1.4:
            raise ValueError(error + "проверьте крупность")
        if action == "compare":
            rows = shot["report"]["rows"]
            if shot["report"].get("mode") == "statuses":
                if len(rows) != 3 or any(len(row) != 2 or not all(
                        isinstance(cell, str) and cell.strip() for cell in row) for row in rows):
                    raise ValueError(error + "нужны два статуса и вывод")
            elif len(rows) != 3 or rows[0][1] - rows[1][1] != rows[2][1]:
                raise ValueError(error + "расхождение не совпадает с исходными числами")
        if action == "folder" and shot["drafts"]["count"] < 1:
            raise ValueError(error + "пустая папка")
        shot["motion"] = dict(kind=action, times=dict(zip(keys, ticks)),
                              scale=cue["scale"], label=cue["result"])


def plan_shot(scene, shot, fps):
    """Select a visual action from available evidence; never invent report figures."""
    phrase = scene["narration"]
    text = phrase.lower()
    seconds = shot["frames"] / fps
    kind, result = "reaction", shot["headline"]
    if "report" in scene:
        kind, result = "compare", scene["report"]["title"]
        shot["report"] = scene["report"]
    elif "drafts" in scene:
        kind, result = "folder", "ЧЕРНОВИКИ"
        shot["drafts"] = scene["drafts"]
    elif scene.get("stamp_text"):
        kind, result = "stamp", scene["stamp_text"]
    elif "crm" in text and "отправ" in text and "свер" not in text:
        kind, result = "dispatch", "Отправлено"
    elif "сорвалась" in text and "сделка" in text:
        kind, result = "stamp", "СДЕЛКА СОРВАЛАСЬ"
    if kind == "reaction" and "свер" in text:
        print(f"Сцена {scene['id']}: без данных сводки оставлен план героя")
    keys = ACTIONS[kind]
    count = len(keys)-1
    step = min(.67, (seconds-.95)/max(1,count-1))
    if count > 1 and step < .5:
        raise ValueError(f"Сцена {scene['id']}: мало времени для {kind}")
    first = min(seconds*.36, seconds-.72-step*(count-1))
    if kind == "stamp":
        first = seconds*.55
    beats = {"cut": round(min(seconds*.28,first*.64),3)}
    beats.update({k:round(first+idx*step,3) for idx,k in enumerate(keys[1:])})
    if kind == "compare":
        shot["report"]["from"] = round(first*fps)
    if kind == "folder":
        shot["drafts"]["from"] = round(first*fps)
    return dict(spokenPhrase=phrase, viewerTakeaway=scene.get("takeaway",shot["headline"]),
                object=scene.get("object",scene["character"]), action=kind, result=result,
                beats=beats, assets=[shot["file"]], scale=scene.get("scale",1.12))
