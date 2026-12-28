"""Команды редакционного конвейера FaktOps."""

import argparse
import fcntl
import json
import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

from .editorial import (
    collect_wordstat, connect, render_plan, save_drafts, select_idea, validate_seed,
)
from .providers import ProviderError, editorial_proposal, wordstat_credentials


DEFAULT_SEED = Path(__file__).with_name("brief.json")


def monday(value):
    try:
        day = date.fromisoformat(value)
    except ValueError:
        raise argparse.ArgumentTypeError("Укажите дату в формате YYYY-MM-DD") from None
    if day.weekday():
        raise argparse.ArgumentTypeError("Дата начала недели должна быть понедельником")
    return day.isoformat()


def load_seed(path):
    return validate_seed(json.loads(path.read_text(encoding="utf-8")))


def regions(value):
    if value == "all":
        return []
    ids = value.split(",")
    if any(not item.isascii() or not item.isdecimal() or int(item) == 0 for item in ids):
        raise argparse.ArgumentTypeError("Укажите all или ID регионов через запятую")
    return sorted({str(int(item)) for item in ids}, key=int)


def parser():
    root = argparse.ArgumentParser(description="Редакционный конвейер FaktOps")
    root.add_argument("--workspace", type=Path, default=Path(os.getenv("CONTENT_WORKSPACE", "content/.local")))
    commands = root.add_subparsers(dest="command", required=True)
    from .produce import arguments
    arguments(commands.add_parser("produce", help="смонтировать выпуск по раскадровке и голосу"))
    commands.add_parser("status", help="показать рабочую папку и сохранённые недели")
    proposal = commands.add_parser("propose", help="создать редактируемое предложение через OpenRouter")
    proposal.add_argument("--seed", type=Path, default=DEFAULT_SEED)
    proposal.add_argument("--model", default=os.getenv("CONTENT_TEXT_MODEL"), required=not os.getenv("CONTENT_TEXT_MODEL"))
    proposal.add_argument("--output", type=Path, required=True)
    today = date.today()
    default_week = (today - timedelta(days=today.weekday())).isoformat()
    for name in ("plan", "report", "select"):
        command = commands.add_parser(name, help={
            "plan": "сохранить идеи, собрать Wordstat и показать недельный план",
            "report": "показать сохранённый план",
            "select": "зафиксировать идею для производства",
        }[name])
        command.add_argument("--week", type=monday, default=default_week)
        if name == "select":
            command.add_argument("idea")
        else:
            command.add_argument("--output", type=Path)
        if name == "plan":
            command.add_argument("--seed", type=Path, default=DEFAULT_SEED)
            command.add_argument("--regions", type=regions, default="all")
            command.add_argument("--offline", action="store_true", help="использовать сохранённые снимки")
    return root


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command == "produce":
            from .produce import run
            run(args)
            return 0
        if args.command == "propose":
            if args.output.exists():
                raise ValueError(f"Файл уже существует: {args.output}")
            proposal = validate_seed(editorial_proposal(load_seed(args.seed), args.model))
            with args.output.open("x", encoding="utf-8") as file:
                file.write(json.dumps(proposal, ensure_ascii=False, indent=2) + "\n")
            return 0
        args.workspace.mkdir(parents=True, exist_ok=True)
        with (args.workspace / ".lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError("Рабочая папка занята другой командой content") from None
            with closing(connect(args.workspace / "editorial.sqlite3")) as db:
                if args.command == "status":
                    print(f"Рабочая папка: {args.workspace.resolve()}")
                    for row in db.execute("SELECT start FROM weeks ORDER BY start DESC"):
                        print(row["start"])
                    return 0
                if args.command == "select":
                    select_idea(db, args.week, args.idea)
                    print(f"Выбрана идея {args.idea} на неделю с {args.week}")
                    return 0
                complete = True
                if args.command == "plan":
                    seed = load_seed(args.seed)
                    save_drafts(db, args.week, args.regions, seed)
                    if not args.offline:
                        phrases = {cluster["phrase"] for cluster in seed["clusters"]}
                        measured = {
                            row["phrase"] for row in db.execute(
                                "SELECT phrase FROM wordstat WHERE week = ? AND total IS NOT NULL", (args.week,),
                            )
                        }
                        if phrases - measured:
                            try:
                                credentials = wordstat_credentials()
                            except ProviderError as exc:
                                complete = False
                                print(exc, file=sys.stderr)
                            else:
                                collect_wordstat(db, args.week, args.regions, sorted(phrases - measured), credentials)
                                errors = db.execute(
                                    "SELECT phrase, error FROM wordstat WHERE week = ? AND total IS NULL", (args.week,),
                                )
                                for error in errors:
                                    if error["phrase"] in phrases:
                                        print(f"{error['phrase']}: {error['error']}", file=sys.stderr)
                                        complete = False
                report = render_plan(db, args.week)
                if args.output:
                    args.output.write_text(report, encoding="utf-8")
                else:
                    print(report, end="")
                return 0 if complete else 2
    except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError, sqlite3.Error, ProviderError) as exc:
        print(f"content: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
