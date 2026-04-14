import asyncio
import csv
import hashlib
import json
import re
import threading
from pathlib import Path
from typing import Optional

from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError

API_ID = 23010756
API_HASH = "e26d293c8c9f0544e0106e7b9ec70f30"

# Public username like "100XAwaited"
# Or private invite link like "https://t.me/+abcd..."
CHANNEL = "https://t.me/+Kv1GE-e5KKNiNTQ0"

OUTPUT_DIR = Path("/Volumes/New Volume/E/100x")
SESSION_NAME = "telegram_archive_session"

# None = full history
LIMIT = None

# If True, only downloads video messages
DOWNLOAD_ONLY_VIDEO_MEDIA = True

# Runtime flags for keyboard control
skip_current = False
quit_all = False


def sanitize_filename(name: str, max_len: int = 180) -> str:
    name = re.sub(r'[<>:"/\\|?*\x00-\x1F]', "_", name)
    name = re.sub(r"\s+", " ", name).strip()
    if not name:
        name = "file"
    return name[:max_len]


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def build_filename(message_id: int, original_name: Optional[str], ext_hint: str = ".mp4") -> str:
    if original_name:
        original_name = sanitize_filename(original_name)
        return f"{message_id}_{original_name}"
    return f"{message_id}{ext_hint}"


def load_completed_message_ids(csv_path: Path) -> set[int]:
    completed = set()
    if not csv_path.exists():
        return completed

    with csv_path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                message_id = int(row["message_id"])
                status = (row.get("status") or "").strip().lower()
                saved_path = row.get("saved_path") or ""

                # Only treat as completed if the previous run marked it downloaded
                # and the file still exists.
                if status == "downloaded" and saved_path and Path(saved_path).exists():
                    completed.add(message_id)
            except Exception:
                continue

    return completed


def progress_callback(downloaded: int, total: int) -> None:
    global skip_current

    if skip_current:
        raise KeyboardInterrupt("Skipped by user")

    if total:
        pct = downloaded * 100 / total
        print(
            f"\r    {downloaded}/{total} bytes ({pct:.1f}%)  "
            f"[type s + Enter to skip, q + Enter to quit]",
            end="",
            flush=True,
        )
    else:
        print(
            f"\r    {downloaded} bytes  [type s + Enter to skip, q + Enter to quit]",
            end="",
            flush=True,
        )


def keyboard_listener() -> None:
    global skip_current, quit_all

    while True:
        try:
            cmd = input().strip().lower()
        except EOFError:
            break

        if cmd == "s":
            skip_current = True
        elif cmd == "q":
            quit_all = True
            skip_current = True
            break


async def sign_in_if_needed(client: TelegramClient) -> None:
    await client.connect()

    if await client.is_user_authorized():
        return

    phone = input("Enter your phone number in international format: ").strip()
    await client.send_code_request(phone)
    code = input("Enter the code you received in Telegram: ").strip()

    try:
        await client.sign_in(phone=phone, code=code)
    except SessionPasswordNeededError:
        password = input("Two-step verification enabled. Enter password: ").strip()
        await client.sign_in(password=password)


async def main() -> None:
    global skip_current, quit_all

    output_videos = OUTPUT_DIR / "videos"
    output_meta = OUTPUT_DIR / "metadata"
    output_videos.mkdir(parents=True, exist_ok=True)
    output_meta.mkdir(parents=True, exist_ok=True)

    csv_path = output_meta / "videos.csv"
    jsonl_path = output_meta / "videos.jsonl"

    completed_ids = load_completed_message_ids(csv_path)
    csv_exists = csv_path.exists()

    client = TelegramClient(SESSION_NAME, API_ID, API_HASH)

    await sign_in_if_needed(client)

    entity = await client.get_entity(CHANNEL)
    channel_title = getattr(entity, "title", None) or getattr(entity, "username", None) or str(CHANNEL)

    print(f"Connected. Archiving from: {channel_title}")
    print("Controls: type 's' then Enter to skip current video, 'q' then Enter to quit.")

    threading.Thread(target=keyboard_listener, daemon=True).start()

    with csv_path.open("a", newline="", encoding="utf-8") as csv_file, \
         jsonl_path.open("a", encoding="utf-8") as jsonl_file:

        writer = csv.DictWriter(
            csv_file,
            fieldnames=[
                "message_id",
                "date_utc",
                "channel",
                "telegram_filename",
                "saved_filename",
                "saved_path",
                "size_bytes",
                "duration_seconds",
                "mime_type",
                "sha256",
                "caption",
                "status",
                "note",
            ],
        )

        if not csv_exists:
            writer.writeheader()

        count_downloaded = 0
        count_skipped_existing = 0
        count_skipped_live = 0

        async for message in client.iter_messages(entity, limit=LIMIT, reverse=True):
            if quit_all:
                break

            if not message or not message.media:
                continue

            if DOWNLOAD_ONLY_VIDEO_MEDIA and not message.video:
                continue

            file_obj = message.file
            if file_obj is None:
                continue

            original_name = file_obj.name
            mime_type = getattr(file_obj, "mime_type", None)
            size_bytes = getattr(file_obj, "size", None)
            duration_seconds = getattr(file_obj, "duration", None)
            caption = message.message or ""

            ext = Path(original_name).suffix if original_name else ""
            if not ext:
                if mime_type == "video/x-matroska":
                    ext = ".mkv"
                elif mime_type == "video/mp4":
                    ext = ".mp4"
                else:
                    ext = ".bin"

            saved_filename = build_filename(message.id, original_name, ext_hint=ext)
            saved_path = output_videos / saved_filename

            # Resume logic: skip if CSV already says this message was downloaded
            # and file still exists.
            if message.id in completed_ids:
                print(f"Skipping already archived from CSV: {saved_filename}")
                count_skipped_existing += 1
                continue

            # Extra safety: skip if exact output file already exists
            if saved_path.exists():
                print(f"Skipping existing file on disk: {saved_filename}")
                file_hash = sha256_file(saved_path)

                record = {
                    "message_id": message.id,
                    "date_utc": message.date.isoformat() if message.date else None,
                    "channel": channel_title,
                    "telegram_filename": original_name,
                    "saved_filename": saved_filename,
                    "saved_path": str(saved_path),
                    "size_bytes": size_bytes,
                    "duration_seconds": duration_seconds,
                    "mime_type": mime_type,
                    "sha256": file_hash,
                    "caption": caption,
                    "status": "downloaded",
                    "note": "file already existed on disk",
                }
                writer.writerow(record)
                jsonl_file.write(json.dumps(record, ensure_ascii=False) + "\n")
                csv_file.flush()
                jsonl_file.flush()

                completed_ids.add(message.id)
                count_skipped_existing += 1
                continue

            skip_current = False
            print(f"Downloading: {saved_filename}")

            try:
                await client.download_media(
                    message,
                    file=saved_path,
                    progress_callback=progress_callback,
                )
                print()

                file_hash = sha256_file(saved_path)

                record = {
                    "message_id": message.id,
                    "date_utc": message.date.isoformat() if message.date else None,
                    "channel": channel_title,
                    "telegram_filename": original_name,
                    "saved_filename": saved_filename,
                    "saved_path": str(saved_path),
                    "size_bytes": size_bytes,
                    "duration_seconds": duration_seconds,
                    "mime_type": mime_type,
                    "sha256": file_hash,
                    "caption": caption,
                    "status": "downloaded",
                    "note": "",
                }

                writer.writerow(record)
                jsonl_file.write(json.dumps(record, ensure_ascii=False) + "\n")
                csv_file.flush()
                jsonl_file.flush()

                completed_ids.add(message.id)
                count_downloaded += 1

            except KeyboardInterrupt:
                print(f"\nSkipped current download: {saved_filename}")

                if saved_path.exists():
                    try:
                        saved_path.unlink()
                    except Exception:
                        pass

                record = {
                    "message_id": message.id,
                    "date_utc": message.date.isoformat() if message.date else None,
                    "channel": channel_title,
                    "telegram_filename": original_name,
                    "saved_filename": saved_filename,
                    "saved_path": str(saved_path),
                    "size_bytes": size_bytes,
                    "duration_seconds": duration_seconds,
                    "mime_type": mime_type,
                    "sha256": "",
                    "caption": caption,
                    "status": "skipped_live",
                    "note": "user skipped during active download",
                }

                writer.writerow(record)
                jsonl_file.write(json.dumps(record, ensure_ascii=False) + "\n")
                csv_file.flush()
                jsonl_file.flush()

                count_skipped_live += 1

                if quit_all:
                    break

                continue

        await client.disconnect()

        print("\nDone.")
        print(f"Downloaded now: {count_downloaded}")
        print(f"Skipped existing/resumed: {count_skipped_existing}")
        print(f"Skipped live by you: {count_skipped_live}")


if __name__ == "__main__":
    asyncio.run(main())