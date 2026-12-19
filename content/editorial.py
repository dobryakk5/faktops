"""Хранение недельного плана, снимков Wordstat и выбора редактора."""

import json
import re
import sqlite3
from datetime import date, datetime, timedelta, timezone

from .providers import ProviderError, wordstat_top


SCHEMA = """
CREATE TABLE IF NOT EXISTS weeks (
    start TEXT PRIMARY KEY,
    regions TEXT NOT NULL,
    seed TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ideas (
    week TEXT NOT NULL REFERENCES weeks(start),
    id TEXT NOT NULL,
    draft TEXT NOT NULL,
    selected INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (week, id)
);
CREATE TABLE IF NOT EXISTS wordstat (
    week TEXT NOT NULL REFERENCES weeks(start),
    phrase TEXT NOT NULL,
    checked_at TEXT NOT NULL,
    total INTEGER,
    response TEXT,
    error TEXT,
    PRIMARY KEY (week, phrase)
);
"""

FIELDS = {
    "groups": ("id", "title", "description"),
    "clusters": ("id", "group", "title", "intent", "phrase"),
    "ideas": ("id", "cluster", "title", "hook", "benefit", "cta", "reason"),
}


def validate_seed(seed):
    if not isinstance(seed, dict) or not isinstance(seed.get("brief"), dict):
        raise ValueError("Бриф должен содержать объект brief")
    for collection, fields in FIELDS.items():
        rows = seed.get(collection)
        if not isinstance(rows, list) or not rows:
            raise ValueError(f"{collection} должен содержать непустой список")
        seen = set()
        for row in rows:
            if not isinstance(row, dict) or any(
                not isinstance(row.get(field), str) or not row[field].strip() for field in fields
            ):
                raise ValueError(f"В {collection} отсутствуют обязательные текстовые поля")
            item_id = row["id"]
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", item_id) or item_id in seen:
                raise ValueError(f"Некорректный или повторяющийся ID в {collection}")
            seen.add(item_id)
    groups = {row["id"] for row in seed["groups"]}
    clusters = {row["id"] for row in seed["clusters"]}
    for row in seed["clusters"]:
        variants = row.get("variants", [])
        if row["group"] not in groups or not isinstance(variants, list) or any(
            not isinstance(value, str) or not value.strip() for value in variants
        ):
            raise ValueError(f"Проверьте группу и варианты фраз кластера {row['id']}")
    for row in seed["ideas"]:
        if row["cluster"] not in clusters or type(row.get("day")) is not int or not 0 <= row["day"] <= 6:
            raise ValueError(f"Проверьте кластер и день идеи {row['id']}")
    return seed


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SCHEMA)
    return db


def encode(value):
    return json.dumps(value, ensure_ascii=False)


def save_drafts(db, week, regions, seed):
    groups = {row["id"]: row for row in seed["groups"]}
    clusters = {row["id"]: row for row in seed["clusters"]}
    policy = encode(regions)
    existing = db.execute("SELECT regions FROM weeks WHERE start = ?", (week,)).fetchone()
    if existing is not None and existing["regions"] != policy:
        raise ValueError("У недели уже задан регион. Используйте тот же срез или другую рабочую папку")
    with db:
        db.execute(
            """INSERT INTO weeks VALUES (?, ?, ?)
               ON CONFLICT(start) DO UPDATE SET seed = excluded.seed""",
            (week, policy, encode(seed)),
        )
        db.execute("DELETE FROM ideas WHERE week = ? AND selected = 0", (week,))
        for draft in seed["ideas"]:
            cluster = clusters[draft["cluster"]]
            details = {
                **draft, "topic": cluster, "group": groups[cluster["group"]], "brief": seed["brief"],
            }
            db.execute(
                "INSERT INTO ideas VALUES (?, ?, ?, 0) ON CONFLICT(week, id) DO NOTHING",
                (week, draft["id"], encode(details)),
            )


def collect_wordstat(db, week, regions, phrases, credentials):
    for phrase in dict.fromkeys(phrases):
        saved = db.execute(
            "SELECT total FROM wordstat WHERE week = ? AND phrase = ?", (week, phrase),
        ).fetchone()
        if saved is not None and saved["total"] is not None:
            continue
        total, response, error = None, None, None
        try:
            total, response = wordstat_top(phrase, regions, *credentials)
        except ProviderError as exc:
            error = str(exc)
        with db:
            db.execute(
                """INSERT INTO wordstat VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(week, phrase) DO UPDATE SET checked_at = excluded.checked_at,
                   total = excluded.total, response = excluded.response, error = excluded.error""",
                (week, phrase, datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 total, encode(response) if response is not None else None, error),
            )


def select_idea(db, week, idea_id):
    with db:
        result = db.execute(
            "UPDATE ideas SET selected = 1 WHERE week = ? AND id = ?", (week, idea_id),
        )
        if not result.rowcount:
            raise ValueError(f"Идея {idea_id} отсутствует в плане на {week}")


def markdown(value):
    return re.sub(r"([|*_\[\]<>])", r"\\\1", " ".join(str(value).split()))


def render_plan(db, week):
    saved = db.execute("SELECT * FROM weeks WHERE start = ?", (week,)).fetchone()
    if saved is None:
        raise ValueError(f"План на {week} ещё не создан")
    seed = json.loads(saved["seed"])
    regions = json.loads(saved["regions"])
    region_label = ", ".join(regions) if regions else "все регионы"
    snapshots = {
        row["phrase"]: row for row in db.execute("SELECT * FROM wordstat WHERE week = ?", (week,))
    }
    drafts = [
        (json.loads(row["draft"]), row["selected"])
        for row in db.execute("SELECT * FROM ideas WHERE week = ? ORDER BY id", (week,))
    ]
    clusters = {row["id"]: row for row in seed["clusters"]}
    for idea, selected in drafts:
        if selected:
            topic = idea["topic"]
            clusters[(topic["id"], topic["phrase"])] = topic
    topics = {(row["id"], row["phrase"]): row for row in clusters.values()}
    lines = [
        "# Контент-план FaktOps", "", f"Неделя с **{week}**.",
        f"Wordstat GetTop · регион **{region_label}** · все устройства · последние 30 дней.", "",
        "Частотность относится к опорной фразе. Темы в плане отобраны по релевантности продукту.", "",
        "## Смысловые группы и спрос", "",
        "| Группа | Кластер | Опорная фраза | Wordstat | Дата замера UTC |",
        "| --- | --- | --- | ---: | --- |",
    ]
    groups = {row["id"]: row["title"] for row in seed["groups"]}
    fresh_since = datetime.now(timezone.utc) - timedelta(days=7)
    ranked = []
    for topic in topics.values():
        snapshot = snapshots.get(topic["phrase"])
        label = "Ожидает замера"
        if snapshot is not None:
            label = snapshot["total"] if snapshot["total"] is not None else snapshot["error"]
            if snapshot["total"] is not None:
                if datetime.fromisoformat(snapshot["checked_at"]) >= fresh_since:
                    ranked.append((snapshot["total"], topic["phrase"]))
                else:
                    label = f"{label} (замер старше 7 дней)"
        cells = (groups.get(topic["group"], topic["group"]), topic["title"], topic["phrase"],
                 label, snapshot["checked_at"][:10] if snapshot else "—")
        lines.append("| " + " | ".join(map(markdown, cells)) + " |")
    if len(ranked) >= 2:
        ordered = [f"«{markdown(phrase)}» ({total})" for total, phrase in sorted(ranked, reverse=True)]
        lines += ["", "По частотности опорных фраз — " + ", ".join(ordered) + "."]
    lines += ["", "## Идеи роликов", ""]
    for idea, selected in sorted(drafts, key=lambda pair: pair[0]["day"]):
        topic = idea["topic"]
        snapshot = snapshots.get(topic["phrase"])
        scheduled = date.fromisoformat(week) + timedelta(days=idea["day"])
        status = "выбрано в производство" if selected else "предложено"
        lines.extend([
            f"### {markdown(idea['title'])}", "",
            f"`{idea['id']}` · {scheduled} · {status}", "",
            f"- Поисковое намерение — {markdown(topic['intent'])}",
            f"- Хук — {markdown(idea['hook'])}",
            f"- Польза — {markdown(idea['benefit'])}",
            f"- Призыв к действию — {markdown(idea['cta'])}",
            f"- Основание выбора — {markdown(idea['reason'])}",
        ])
        if snapshot is not None and snapshot["response"] is not None:
            response = json.loads(snapshot["response"])
            for key, label in (("results", "Популярные формулировки"), ("associations", "Ассоциации Wordstat для проверки")):
                items = response.get(key) or []
                phrases = [f"{markdown(item['phrase'])} ({markdown(item.get('count', '—'))})"
                           for item in items[:3] if isinstance(item, dict) and item.get("phrase")]
                if phrases:
                    lines.append(f"- {label} — {', '.join(phrases)}")
        lines.append("")
    return "\n".join(lines)
