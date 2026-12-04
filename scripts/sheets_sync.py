#!/usr/bin/env python3
"""
sheets_sync.py
Reads upcoming topics and writes completion status + YouTube URLs to Google Sheets
using Google Sheets API v4 (OAuth 2.0 cached at data/sheets_token.json).
"""

import argparse
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
TOKEN_PATH = Path("data/sheets_token.json")
SECRETS_PATH = Path("data/client_secrets.json")
DEFAULT_SHEET_ID = "1oltOYEh7NPMifIADTigMFNkZTSC-ZfVUqa7s1KDdic4"
DEFAULT_TAB = os.environ.get("GOOGLE_SHEET_TAB", "dopamine and digital ")


def _tab_prefix(tab: Optional[str] = None) -> str:
    t = tab or os.environ.get("GOOGLE_SHEET_TAB") or DEFAULT_TAB
    return f"'{t}'"


def get_sheets_credentials() -> Credentials:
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
    if not SECRETS_PATH.exists():
        raise FileNotFoundError(f"Missing {SECRETS_PATH}")
    flow = InstalledAppFlow.from_client_secrets_file(str(SECRETS_PATH), SCOPES)
    creds = flow.run_local_server(port=0)
    TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    print(f"[OK] Saved Google Sheets OAuth token to {TOKEN_PATH}")
    return creds


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return s[:48] or "short_topic"


def get_all_past_topics(spreadsheet_id: str) -> List[str]:
    """Returns all existing Topic and Slug strings from the sheet for deduplication."""
    creds = get_sheets_credentials()
    service = build("sheets", "v4", credentials=creds)
    res = (
        service.spreadsheets()
        .values()
        .get(spreadsheetId=spreadsheet_id, range=f"{_tab_prefix()}!A1:C200")
        .execute()
    )
    values: List[List[str]] = res.get("values", [])
    seen: List[str] = []
    for row in values[1:]:
        topic = row[1].strip() if len(row) > 1 else ""
        slug = row[2].strip() if len(row) > 2 else ""
        if topic:
            seen.append(f"{topic} ({slug})" if slug else topic)
    return seen


def fetch_next_row(spreadsheet_id: str) -> Optional[Tuple[int, Dict[str, str]]]:
    """Returns (1-based row_number, row_dict) for the first 'ready' or 'queued' row."""
    creds = get_sheets_credentials()
    service = build("sheets", "v4", credentials=creds)
    res = (
        service.spreadsheets()
        .values()
        .get(spreadsheetId=spreadsheet_id, range=f"{_tab_prefix()}!A1:H200")
        .execute()
    )
    values: List[List[str]] = res.get("values", [])
    if len(values) < 2:
        return None

    headers = [h.strip() for h in values[0]]
    for idx, row in enumerate(values[1:], start=2):
        padded = row + [""] * (len(headers) - len(row))
        row_dict = dict(zip(headers, padded))
        status = row_dict.get("Status", "").strip().lower()
        topic = row_dict.get("Topic", "").strip()
        if status in ("ready", "queued") and topic:
            if not row_dict.get("ID"):
                row_dict["ID"] = f"item_{idx - 1:03d}"
            if not row_dict.get("Slug"):
                row_dict["Slug"] = slugify(topic)
            return idx, row_dict
    return None


def append_generated_topic(spreadsheet_id: str, item_id: str, topic: str, slug: str) -> int:
    """Appends a new auto-generated topic row to Sheet1 and returns its 1-based row index."""
    creds = get_sheets_credentials()
    service = build("sheets", "v4", credentials=creds)
    body = {"values": [[item_id, topic, slug, "queued", "auto_discover", "", "", "Auto-generated"]]}
    res = (
        service.spreadsheets()
        .values()
        .append(
            spreadsheetId=spreadsheet_id,
            range=f"{_tab_prefix()}!A:H",
            valueInputOption="USER_ENTERED",
            body=body,
        )
        .execute()
    )
    updated_range = res.get("updates", {}).get("updatedRange", f"{_tab_prefix()}!A2")
    m = re.search(r"(\d+)$", updated_range)
    return int(m.group(1)) if m else 2


def mark_row_completed(
    spreadsheet_id: str,
    row_num: int,
    item_id: str,
    slug: str,
    youtube_url: str,
    completed_at: str,
    notes: str = "Published via Autopilot",
    topic: Optional[str] = None,
) -> None:
    """Updates ID, Topic (if provided), Slug, Status, YouTube URL, Completed At, Notes on the given row."""
    creds = get_sheets_credentials()
    service = build("sheets", "v4", credentials=creds)
    tab = _tab_prefix()
    if topic:
        service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f"{tab}!A{row_num}:B{row_num}",
            valueInputOption="USER_ENTERED",
            body={"values": [[item_id, topic]]},
        ).execute()
    else:
        service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f"{tab}!A{row_num}",
            valueInputOption="USER_ENTERED",
            body={"values": [[item_id]]},
        ).execute()
    service.spreadsheets().values().update(
        spreadsheetId=spreadsheet_id,
        range=f"{tab}!C{row_num}:H{row_num}",
        valueInputOption="USER_ENTERED",
        body={"values": [[slug, "completed", "autopilot", youtube_url, completed_at, notes]]},
    ).execute()
    print(f"[OK] Updated Google Sheet row {row_num}: {youtube_url}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Google Sheets sync helper for YouTube Autopilot")
    parser.add_argument("--auth-only", action="store_true", help="Run OAuth login and cache data/sheets_token.json")
    parser.add_argument("--sheet-id", default=os.environ.get("GOOGLE_SHEET_ID", DEFAULT_SHEET_ID))
    args = parser.parse_args()

    if args.auth_only:
        get_sheets_credentials()
        return

    found = fetch_next_row(args.sheet_id)
    print("Next row in sheet:", found)


if __name__ == "__main__":
    main()
