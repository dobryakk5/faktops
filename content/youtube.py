"""Authorize and schedule local FaktOps exports on the configured YouTube channel."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import os

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

CHANNEL = "UCKrqmODFuQ24Cw8hJtuWiSQ"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.readonly"]
STATE = Path(__file__).parent / ".local/youtube"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("auth")
    schedule = commands.add_parser("schedule", aliases=["upload"])
    schedule.add_argument("file", type=Path)
    schedule.add_argument("--title", required=True)
    schedule.add_argument("--description", required=True)
    schedule.add_argument("--at", type=datetime.fromisoformat)
    args = parser.parse_args()
    os.umask(0o077)
    token = STATE / "token.json"
    if args.command == "auth":
        flow = InstalledAppFlow.from_client_secrets_file(str(STATE / "client.json"), SCOPES,
                                                        autogenerate_code_verifier=True)
        credentials = flow.run_local_server(port=0, open_browser=False, timeout_seconds=600,
                                            authorization_prompt_message="{url}")
    else:
        if (args.command == "schedule" and not args.at) or (args.at and (args.at.tzinfo is None or args.at <= datetime.now(timezone.utc))):
            parser.error("--at требует часовой пояс и время в будущем")
        if not args.file.is_file():
            parser.error("Видеофайл отсутствует")
        credentials = Credentials.from_authorized_user_file(str(token), SCOPES)
        if not credentials.valid:
            credentials.refresh(Request())
    youtube = build("youtube", "v3", credentials=credentials, cache_discovery=False)
    channels = youtube.channels().list(part="id", mine=True).execute()["items"]
    if {channel["id"] for channel in channels} != {CHANNEL}:
        raise SystemExit("OAuth авторизован для другого канала. Загрузка остановлена.")
    token.write_text(credentials.to_json())
    if args.command == "auth":
        print(f"Канал {CHANNEL} подключён")
        return
    publish_at = args.at.astimezone(timezone.utc).isoformat() if args.at else None
    receipt = STATE / (args.file.stem + ".upload")
    try:
        # Keep a marker even when the response is lost, so retries cannot duplicate a video.
        with receipt.open("x") as marker:
            marker.write("Проверьте YouTube Studio перед повтором.\n")
    except FileExistsError:
        raise SystemExit(receipt.read_text())
    upload = youtube.videos().insert(
        part="snippet,status",
        notifySubscribers=True,
        body={"snippet": {"title": args.title, "description": args.description,
                          "categoryId": "27", "defaultLanguage": "ru"},
              "status": {"privacyStatus": "private", **({"publishAt": publish_at} if publish_at else {}),
                         "selfDeclaredMadeForKids": False}},
        media_body=MediaFileUpload(str(args.file), mimetype="video/mp4", resumable=True),
    )
    result = upload.execute(num_retries=2)
    video_id = result["id"]
    link = f"https://youtube.com/shorts/{video_id}"
    receipt.write_text(f"{link}\n")
    status = youtube.videos().list(part="status", id=video_id).execute()["items"][0]["status"]
    if not publish_at and status["privacyStatus"] == "private" and not status.get("publishAt"):
        print(link)
        return
    remote_at = status.get("publishAt")
    if status["privacyStatus"] != "private" or not remote_at or datetime.fromisoformat(remote_at) != args.at:
        raise SystemExit(f"YouTube принял файл, но расписание не подтверждено. {link}")
    receipt.write_text(f"{link}\n{remote_at}\n")
    print(receipt.read_text(), end="")


if __name__ == "__main__":
    main()
