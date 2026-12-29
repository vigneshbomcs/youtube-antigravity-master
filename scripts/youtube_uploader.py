#!/usr/bin/env python3
"""
youtube_uploader.py
Uploads final_video.mp4, metadata (title, description, tags), optional thumbnail,
and first comment directly to YouTube via YouTube Data API v3 (OAuth 2.0).

One-time setup:
1. Place OAuth 2.0 Desktop client credentials at data/client_secrets.json
2. Run: .venv\\Scripts\\python.exe scripts/youtube_uploader.py --auth-only
3. Future runs are 100% unattended using the cached token at data/youtube_token.json
"""

import argparse
import io
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload, MediaIoBaseUpload

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]

DEFAULT_SECRETS_PATHS = [
    Path("data/client_secrets.json"),
    Path("client_secrets.json"),
]
TOKEN_PATH = Path("data/youtube_token.json")


def find_latest_output_dir(output_base: Path = Path("output")) -> Path:
    """Finds the most recently modified output directory containing final_video.mp4 and metadata.txt."""
    candidates = sorted(
        [
            d
            for d in output_base.iterdir()
            if d.is_dir() and (d / "final_video.mp4").exists() and (d / "metadata.txt").exists()
        ],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError(
            "No output directory with final_video.mp4 and metadata.txt found. Pass --dir."
        )
    return candidates[0]


def parse_metadata_txt(metadata_path: Path) -> Dict[str, object]:
    """Parses Title A, SEO Description, Tags, and Pinned Comment from metadata.txt."""
    raw = metadata_path.read_text(encoding="utf-8")

    # Split into numbered sections using headers like "1. ...", "2. ...", "3. ...", "4. ..."
    sec1 = re.search(r"1\.\s+THREE HIGH-CTR.*?\n-+\n(.*?)(?=\n2\.\s+HIGH-CONVERTING)", raw, re.S)
    sec2 = re.search(r"2\.\s+HIGH-CONVERTING.*?\n-+\n(.*?)(?=\n3\.\s+YOUTUBE STUDIO TAGS)", raw, re.S)
    sec3 = re.search(r"3\.\s+YOUTUBE STUDIO TAGS.*?\n-+\n(.*?)(?=\n4\.\s+READY-TO-PASTE PINNED COMMENT)", raw, re.S)
    sec4 = re.search(r"4\.\s+READY-TO-PASTE PINNED COMMENT.*?\n-+\n(.*)$", raw, re.S)

    title = "Dopamine & Digital Short"
    if sec1:
        for line in sec1.group(1).strip().splitlines():
            m = re.match(r"\[Title A[^\]]*\]\s*:\s*(.+)", line.strip())
            if m:
                title = m.group(1).strip()
                break
        if title == "Dopamine & Digital Short":
            first_line = sec1.group(1).strip().splitlines()[0]
            title = re.sub(r"^\[[^\]]+\]\s*:\s*", "", first_line).strip()

    description = sec2.group(1).strip() if sec2 else ""
    tags: List[str] = []
    if sec3:
        tags = [t.strip() for t in sec3.group(1).strip().split(",") if t.strip()]
    pinned_comment = sec4.group(1).strip() if sec4 else ""

    return {
        "title": title[:100],  # YouTube hard limit: 100 chars
        "description": description[:5000],
        "tags": tags,
        "pinned_comment": pinned_comment,
    }


def get_credentials(secrets_path: Optional[Path] = None) -> Credentials:
    """Loads cached OAuth credentials or runs local browser OAuth flow."""
    creds: Optional[Credentials] = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
        return creds

    resolved_secret = secrets_path
    if not resolved_secret:
        for p in DEFAULT_SECRETS_PATHS:
            if p.exists():
                resolved_secret = p
                break

    if not resolved_secret or not resolved_secret.exists():
        raise FileNotFoundError(
            "Missing OAuth client_secrets.json. Download Desktop OAuth 2.0 credentials from "
            "Google Cloud Console (YouTube Data API v3 enabled) and save to data/client_secrets.json."
        )

    flow = InstalledAppFlow.from_client_secrets_file(str(resolved_secret), SCOPES)
    creds = flow.run_local_server(port=0)
    TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    print(f"[OK] Saved YouTube OAuth token to {TOKEN_PATH}")
    return creds


DEFAULT_PLAYLIST_TITLE = "Psychological Facts and Theories"

TARGET_LANGUAGES: List[Tuple[str, str]] = [
    ("hi", "Hindi"),
    ("ta", "Tamil"),
    ("kn", "Kannada"),
    ("ml", "Malayalam"),
    ("te", "Telugu"),
    ("zh-Hans", "Chinese (Simplified)"),
    ("ko", "Korean"),
    ("ja", "Japanese"),
    ("es", "Spanish"),
    ("pt-BR", "Portuguese (Brazil)"),
    ("id", "Indonesian"),
    ("fr", "French"),
    ("de", "German"),
    ("ar", "Arabic"),
]

GEMINI_TRANSLATE_MODELS = (
    "gemini-4-hydrogen",
    "gemini-3.8-flash",
    "gemini-3.7-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
)


def _gemini_json(prompt: str) -> Any:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return None
    from google import genai

    client = genai.Client(api_key=api_key)
    for model_name in GEMINI_TRANSLATE_MODELS:
        try:
            res = client.models.generate_content(model=model_name, contents=prompt)
            raw = (getattr(res, "text", None) or "").strip()
            if raw.startswith("```"):
                raw = re.sub(r"^```[a-zA-Z]*\s*", "", raw)
                raw = re.sub(r"\s*```$", "", raw)
            if raw:
                return json.loads(raw)
        except Exception:
            continue
    return None


def _fmt_srt_ts(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, milli = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{milli:03d}"


def attach_14_localizations(
    youtube: Any, video_id: str, title: str, description: str, category_id: str
) -> None:
    """Translates title and description into 14 languages and attaches them via YouTube localizations."""
    lang_list = ", ".join(f"{code} ({name})" for code, name in TARGET_LANGUAGES)
    prompt = (
        f"Translate the YouTube Short title (max 95 chars) and description into these 14 languages: {lang_list}.\n"
        "Return ONLY a JSON object mapping each language code exactly as given to {\"title\": \"...\", \"description\": \"...\"}.\n\n"
        f"Title: {title}\n\nDescription:\n{description[:1500]}"
    )
    translated = _gemini_json(prompt)
    if not isinstance(translated, dict):
        print("[WARN] Skipping 14-language localizations (Gemini unavailable).")
        return

    localizations: Dict[str, Dict[str, str]] = {}
    for code, _ in TARGET_LANGUAGES:
        entry = translated.get(code)
        if isinstance(entry, dict) and entry.get("title"):
            localizations[code] = {
                "title": str(entry["title"])[:100],
                "description": str(entry.get("description", description))[:5000],
            }

    if not localizations:
        return

    youtube.videos().update(
        part="snippet,localizations",
        body={
            "id": video_id,
            "snippet": {
                "title": title[:100],
                "description": description[:5000],
                "categoryId": category_id,
                "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
                "defaultAudioLanguage": "en",
            },
            "localizations": localizations,
        },
    ).execute()
    print(f"[OK] Attached {len(localizations)}/14 localized titles & descriptions.")


def upload_14_subtitles(youtube: Any, video_id: str, captions_path: Path) -> None:
    """Builds SRT from captions.json and uploads 14-language subtitles via YouTube Captions API."""
    if not captions_path.exists():
        return
    cap_data = json.loads(captions_path.read_text(encoding="utf-8"))
    segments = cap_data.get("caption_segments", [])
    if not segments:
        return

    lines = [str(seg.get("text", "")).strip() for seg in segments]
    lang_list = ", ".join(f"{code} ({name})" for code, name in TARGET_LANGUAGES)
    prompt = (
        f"Translate this ordered list of {len(lines)} short caption lines into these 14 languages: {lang_list}.\n"
        "Return ONLY a JSON object mapping each language code to an array of exactly "
        f"{len(lines)} translated strings.\n\n"
        f"Lines:\n{json.dumps(lines, ensure_ascii=False)}"
    )
    translated = _gemini_json(prompt)
    if not isinstance(translated, dict):
        print("[WARN] Skipping 14-language subtitles (Gemini unavailable).")
        return

    uploaded_count = 0
    for code, name in TARGET_LANGUAGES:
        tr_lines = translated.get(code)
        if not isinstance(tr_lines, list) or len(tr_lines) != len(segments):
            continue
        srt_blocks = []
        for idx, (seg, txt) in enumerate(zip(segments, tr_lines), start=1):
            srt_blocks.append(
                f"{idx}\n{_fmt_srt_ts(float(seg['start']))} --> {_fmt_srt_ts(float(seg['end']))}\n{str(txt).strip()}\n"
            )
        srt_bytes = ("\n".join(srt_blocks)).encode("utf-8")
        media = MediaIoBaseUpload(io.BytesIO(srt_bytes), mimetype="application/octet-stream", resumable=False)
        try:
            youtube.captions().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": video_id,
                        "language": code,
                        "name": name,
                        "isDraft": False,
                    }
                },
                media_body=media,
            ).execute()
            uploaded_count += 1
        except HttpError as exc:
            print(f"[WARN] Subtitle {code} failed: {exc}")
    print(f"[OK] Uploaded {uploaded_count}/14 subtitle tracks.")


def get_or_create_playlist(youtube: Any, title: str) -> str:
    """Finds a playlist by title on the authenticated channel, or creates it."""
    req = youtube.playlists().list(part="snippet", mine=True, maxResults=50)
    res = req.execute()
    for item in res.get("items", []):
        if item.get("snippet", {}).get("title", "").strip().lower() == title.strip().lower():
            return item["id"]

    created = youtube.playlists().insert(
        part="snippet,status",
        body={
            "snippet": {
                "title": title,
                "description": "Psychological facts, brain biases, and hormone theories explained simply.",
            },
            "status": {"privacyStatus": "public"},
        },
    ).execute()
    print(f"[OK] Created YouTube playlist '{title}' ({created['id']})")
    return created["id"]


def add_video_to_playlist(youtube: Any, video_id: str, playlist_title: str) -> None:
    """Adds the uploaded video to the named playlist."""
    playlist_id = get_or_create_playlist(youtube, playlist_title)
    youtube.playlistItems().insert(
        part="snippet",
        body={
            "snippet": {
                "playlistId": playlist_id,
                "resourceId": {"kind": "youtube#video", "videoId": video_id},
            }
        },
    ).execute()
    print(f"[OK] Added {video_id} to playlist '{playlist_title}'")


def upload_video(
    outdir: Path,
    privacy: str = "public",
    category_id: str = "27",
    set_thumbnail: bool = False,
    post_comment: bool = True,
    secrets_path: Optional[Path] = None,
    playlist_title: Optional[str] = DEFAULT_PLAYLIST_TITLE,
    publish_at: Optional[str] = None,
) -> str:
    """Uploads final_video.mp4 with metadata and optional comment to YouTube."""
    video_path = outdir / "final_video.mp4"
    metadata_path = outdir / "metadata.txt"
    thumbnail_path = outdir / "thumbnail.png"

    if not video_path.exists():
        raise FileNotFoundError(f"Missing video file: {video_path}")
    if not metadata_path.exists():
        raise FileNotFoundError(f"Missing metadata file: {metadata_path}")

    meta = parse_metadata_txt(metadata_path)
    creds = get_credentials(secrets_path)
    youtube = build("youtube", "v3", credentials=creds)

    status_obj: Dict[str, Any] = {
        "privacyStatus": "private" if publish_at else privacy,
        "selfDeclaredMadeForKids": False,
    }
    if publish_at:
        status_obj["publishAt"] = publish_at

    body = {
        "snippet": {
            "title": meta["title"],
            "description": meta["description"],
            "tags": meta["tags"],
            "categoryId": category_id,
            "defaultLanguage": "en",
        },
        "status": status_obj,
    }

    media = MediaFileUpload(str(video_path), mimetype="video/mp4", chunksize=4 * 1024 * 1024, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    print(f"[INFO] Uploading {video_path} | Title: {meta['title']}")
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"[UPLOAD] {int(status.progress() * 100)}%")

    video_id = response["id"]
    video_url = (
        f"https://www.youtube.com/watch?v={video_id}"
        if publish_at
        else f"https://youtube.com/shorts/{video_id}"
    )
    actual_privacy = status_obj["privacyStatus"]
    sched_note = f", publishAt={publish_at}" if publish_at else ""
    print(f"[OK] Video uploaded: {video_url} (privacy={actual_privacy}{sched_note})")

    if set_thumbnail and thumbnail_path.exists():
        try:
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(thumbnail_path), mimetype="image/png"),
            ).execute()
            print(f"[OK] Thumbnail uploaded from {thumbnail_path}")
        except HttpError as exc:
            print(f"[WARN] Thumbnail upload skipped (may require verified channel): {exc}")

    if post_comment and meta["pinned_comment"]:
        try:
            youtube.commentThreads().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": video_id,
                        "topLevelComment": {
                            "snippet": {
                                "textOriginal": meta["pinned_comment"],
                            }
                        },
                    }
                },
            ).execute()
            print("[OK] First comment posted (Note: YouTube API does not support auto-pinning; pin in Studio if desired).")
        except HttpError as exc:
            print(f"[WARN] Comment post failed: {exc}")

    if playlist_title:
        try:
            add_video_to_playlist(youtube, video_id, playlist_title)
        except HttpError as exc:
            print(f"[WARN] Playlist add failed: {exc}")

    try:
        attach_14_localizations(youtube, video_id, str(meta["title"]), str(meta["description"]), category_id)
    except Exception as exc:
        print(f"[WARN] 14-language localization failed: {exc}")

    try:
        upload_14_subtitles(youtube, video_id, outdir / "captions.json")
    except Exception as exc:
        print(f"[WARN] 14-language subtitles failed: {exc}")

    return video_id


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload produced Short/video to YouTube via YouTube Data API v3.")
    parser.add_argument("--dir", default=None, help="Output folder containing final_video.mp4 and metadata.txt")
    parser.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    parser.add_argument("--category", default="27", help="YouTube categoryId (27=Education, 28=Science & Tech)")
    parser.add_argument("--thumbnail", action="store_true", help="Also upload thumbnail.png (for long-form)")
    parser.add_argument("--no-comment", action="store_true", help="Skip posting the first comment")
    parser.add_argument("--secrets", default=None, help="Path to OAuth client_secrets.json")
    parser.add_argument("--playlist", default=DEFAULT_PLAYLIST_TITLE, help="Playlist title to add uploaded video into")
    parser.add_argument("--publish-at", default=None, help="ISO-8601 UTC timestamp to schedule publish (e.g. 2026-12-30T12:30:00Z)")
    parser.add_argument("--auth-only", action="store_true", help="Only run OAuth login and cache token")
    args = parser.parse_args()

    secrets_path = Path(args.secrets) if args.secrets else None
    if args.auth_only:
        get_credentials(secrets_path)
        print("[OK] Authentication complete. Ready for unattended uploads.")
        return

    outdir = Path(args.dir) if args.dir else find_latest_output_dir()
    upload_video(
        outdir=outdir,
        privacy=args.privacy,
        category_id=args.category,
        set_thumbnail=args.thumbnail,
        post_comment=not args.no_comment,
        secrets_path=secrets_path,
        playlist_title=args.playlist,
        publish_at=args.publish_at,
    )


if __name__ == "__main__":
    main()
