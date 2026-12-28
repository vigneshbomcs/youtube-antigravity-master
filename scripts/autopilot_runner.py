#!/usr/bin/env python3
"""
autopilot_runner.py
End-to-end cloud runner for GitHub Actions (and local runs):
1. Picks the next 'ready' or 'queued' item from data/inputs.json.
2. If the item has no 'scenes' (auto_discover), uses gemini-4-hydrogen to write a 6-scene Short script.
3. Generates Edge-TTS voiceover + captions.json via tts_generator.py.
4. Copies any pre-dropped .mp4/.png/.jpg clips from clips_inbox/<slug>/ into <outdir>/scene_videos/ or scene_images_3d/.
5. Generates metadata.txt if missing, assembles final_video.mp4 via video_assembler.py, and uploads via youtube_uploader.py.
6. Marks the item 'completed' in data/inputs.json.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

from sheets_sync import (
    DEFAULT_SHEET_ID,
    TOKEN_PATH as SHEETS_TOKEN_PATH,
    append_generated_topic,
    fetch_next_row,
    get_all_past_topics,
    mark_row_completed,
)


GEMINI_FALLBACK_MODELS = (
    "gemini-4-hydrogen",
    "gemini-3.8-flash",
    "gemini-3.7-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
)


def _call_gemini_with_fallback(client: Any, prompt: str) -> str:
    """Calls Gemini across a prioritized backup model chain so 503/429 spikes never break publishing."""
    import time

    last_err: Optional[Exception] = None
    for model_name in GEMINI_FALLBACK_MODELS:
        for attempt in range(2):
            try:
                res = client.models.generate_content(model=model_name, contents=prompt)
                raw = (getattr(res, "text", None) or "").strip()
                if raw:
                    print(f"[INFO] Script generated using model: {model_name}")
                    return raw
            except Exception as exc:
                last_err = exc
                print(f"[WARN] Model {model_name} (attempt {attempt + 1}) unavailable: {str(exc)[:140]}")
                if attempt == 0 and any(tok in str(exc) for tok in ("503", "429", "UNAVAILABLE", "high demand")):
                    time.sleep(2)
                    continue
                break
    raise RuntimeError(f"All Gemini backup models failed. Last error: {last_err}")


def generate_auto_script(
    item: Dict[str, Any],
    channel_profile: Dict[str, Any],
    avoid_topics: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Uses Gemini (with automatic multi-model fallback) to generate a 6-scene Short script without repeating past Sheet topics."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is required for auto_discover items without pre-written scenes.")

    from google import genai

    client = genai.Client(api_key=api_key)
    pillars = item.get("discovery_parameters", {}).get("topic_pillars", [channel_profile.get("niche", "Psychology")])
    avoid_block = ""
    if avoid_topics:
        avoid_list = "\n".join(f"- {t}" for t in avoid_topics[-60:])
        avoid_block = (
            "\nALREADY COVERED TOPICS (DO NOT REPEAT OR REPHRASE ANY OF THESE):\n"
            f"{avoid_list}\n"
        )
    prompt = (
        f"You are writing a 45-50 second YouTube Short for the channel '{channel_profile.get('selected_name', 'Dopamine & Digital')}'.\n"
        f"Topic: {item.get('topic', '')}\n"
        f"Topic pillars: {pillars}\n"
        f"Audience rule: {channel_profile.get('audience_rule', 'Plain English + real science.')}\n"
        f"{avoid_block}\n"
        "TONE & FLOW (Mr. Tamilan Stories conversational storytelling style, in English):\n"
        "- Scene 1 (hook, 0-3s): Open straight into a vivid real-life story moment—no intro, no jargon.\n"
        "- Scenes 2-4 (story build-up & twist): Calm, natural 'friend telling a story' vibe with natural pauses (...), leading to the real-world twist or study.\n"
        "- Scene 5 (named reveal + definition): Explicitly say 'This is called [Term Name]...' and explain its 1-sentence definition clearly. Include 'definition_title' and 'definition_text' on this scene so it displays visually on screen.\n"
        "- Scene 6 (cta): Warm, complete closing takeaway + follow CTA.\n\n"
        "TITLE RULE (CRITICAL FOR YOUTUBE SEARCH):\n"
        "- Title A MUST keep the curiosity hook AND explicitly include the named effect/theory/hormone in parentheses at the end, e.g.: 'Why You Answer Tiny Emails Instead of Real Work (The Mere Urgency Effect)'. Keep Title A under 95 characters.\n\n"
        "Return ONLY valid JSON with keys:\n"
        '{"slug": "short_snake_case_slug", "topic": "...", "psych_principle": "...", '
        '"title_variants": ["Title A", "Title B", "Title C"], '
        '"scenes": ['
        '{"id": "hook", "phase": "STORY", "narration": "...", "highlight_color": "#FFD646"}, '
        '{"id": "fact_1", "phase": "BUILDUP", "narration": "...", "highlight_color": "#FFD646"}, '
        '{"id": "fact_2", "phase": "TWIST", "narration": "...", "highlight_color": "#FFD646"}, '
        '{"id": "fact_3", "phase": "INSIGHT", "narration": "...", "highlight_color": "#FFD646"}, '
        '{"id": "fix", "phase": "DEFINITION", "narration": "This is called...", "definition_title": "TERM NAME", "definition_text": "Short 1-line plain-English definition.", "highlight_color": "#FFD646"}, '
        '{"id": "cta", "phase": "DOPAMINE & DIGITAL", "narration": "Follow Dopamine and Digital for tomorrow\'s brain secret.", "highlight_color": "#FFD646"}'
        "]}"
    )
    raw = _call_gemini_with_fallback(client, prompt)
    if raw.startswith("```"):
        raw = raw.strip("`").lstrip("json").strip()
    m_json = re.search(r"\{.*\}", raw, flags=re.DOTALL)
    generated = json.loads(m_json.group(0) if m_json else raw)

    merged = dict(item)
    merged["slug"] = generated.get("slug", item.get("slug", "auto_short"))
    merged["topic"] = generated.get("topic", "Psychology Fact")
    merged["psych_principle"] = generated.get("psych_principle", "Behavioral Psychology")
    merged["title_variants"] = generated.get("title_variants", [merged["topic"]])
    merged["scenes"] = generated["scenes"]
    merged.setdefault("voice", channel_profile.get("default_voice", "en-US-ChristopherNeural"))
    merged.setdefault("rate", channel_profile.get("default_rate", "+2%"))
    return merged


def _ensure_term_in_title(title: str, script_data: Dict[str, Any]) -> str:
    """Ensures the published YouTube title includes the named effect/theory/hormone for Search SEO."""
    term = (script_data.get("psych_principle") or "").strip()
    if not term or term.lower() in ("behavioral psychology", "psychology"):
        for sc in script_data.get("scenes", []):
            dt = (sc.get("definition_title") or "").strip()
            if dt:
                term = dt.title()
                break
    if term and term.lower() not in title.lower():
        suffix = f" ({term})"
        max_base = 100 - len(suffix)
        if max_base > 25:
            base = title[:max_base].rstrip(" .:-–—")
            return f"{base}{suffix}"
    return title[:100]


def write_metadata_txt(script_data: Dict[str, Any], outdir: Path, channel_profile: Dict[str, Any]) -> None:
    meta_path = outdir / "metadata.txt"
    if meta_path.exists():
        return

    titles = script_data.get("title_variants") or [script_data.get("topic", "Dopamine & Digital Short")]
    t1 = _ensure_term_in_title(titles[0], script_data)
    t2 = titles[1] if len(titles) > 1 else t1
    t3 = titles[2] if len(titles) > 2 else t1
    term = (script_data.get("psych_principle") or "").strip()
    term_tag = re.sub(r"[^a-zA-Z0-9]+", "", term).lower()
    extra_hash = f" #{term_tag}" if term_tag else ""
    extra_tag = f", {term.lower()}" if term else ""
    hook = (script_data.get("scenes") or [{}])[0].get("narration", "")
    lead_url = channel_profile.get("primary_lead_magnet_url", "")

    content = f"""====================================================================
YOUTUBE UPLOAD & PACKAGING METADATA (SHORT FORMAT)
====================================================================

1. THREE HIGH-CTR A/B TEST TITLES
--------------------------------------------------------------------
[Title A - Curiosity + Contrarian]: {t1}
[Title B - Named Psychology Mechanism]: {t2}
[Title C - Direct Daily Pain Point]: {t3}

2. HIGH-CONVERTING SEO DESCRIPTION
--------------------------------------------------------------------
{t1}

{hook}

Free Resource: {lead_url}

#shorts #psychology #dopamine #brainscience #mindset #dopamineanddigital{extra_hash}

3. YOUTUBE STUDIO TAGS (COMMA-SEPARATED)
--------------------------------------------------------------------
dopamine and digital, psychology facts, brain science, neuroscience, mindset, human behavior, mental health{extra_tag}

4. READY-TO-PASTE PINNED COMMENT (POST IMMEDIATELY AFTER UPLOAD)
--------------------------------------------------------------------
What do you think about this? Drop your thoughts below!
"""
    meta_path.write_text(content, encoding="utf-8")


def copy_inbox_media(slug: str, outdir: Path) -> None:
    inbox = Path("clips_inbox") / slug
    if not inbox.exists():
        return
    vids = [p for p in inbox.iterdir() if p.is_file() and p.suffix.lower() in (".mp4", ".mov", ".webm")]
    imgs = [p for p in inbox.iterdir() if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg")]
    if vids:
        dst = outdir / "scene_videos"
        dst.mkdir(parents=True, exist_ok=True)
        for p in vids:
            shutil.copy2(p, dst / p.name)
    if imgs:
        dst = outdir / "scene_images_3d"
        dst.mkdir(parents=True, exist_ok=True)
        for p in imgs:
            shutil.copy2(p, dst / p.name)


def run_autopilot(privacy: str = "public", skip_upload: bool = False) -> Optional[Path]:
    load_dotenv()
    inputs_path = Path("data/inputs.json")
    data = json.loads(inputs_path.read_text(encoding="utf-8"))
    channel_profile = data.get("channel_profile", {})
    queue = data.get("production_queue", [])

    sheet_id = os.environ.get("GOOGLE_SHEET_ID", DEFAULT_SHEET_ID)
    use_sheets = SHEETS_TOKEN_PATH.exists()
    sheet_row_num: Optional[int] = None
    target_idx: Optional[int] = None
    item: Optional[Dict[str, Any]] = None

    avoid_topics: List[str] = []
    if use_sheets:
        avoid_topics = get_all_past_topics(sheet_id)
        found = fetch_next_row(sheet_id)
        if found:
            sheet_row_num, row_dict = found
            item_id = row_dict["ID"]
            slug = row_dict["Slug"]
            topic = row_dict["Topic"]
            # Reuse pre-written scenes from inputs.json if matching ID/slug exists
            match_idx = next(
                (i for i, q in enumerate(queue) if q.get("id") == item_id or q.get("slug") == slug),
                None,
            )
            if match_idx is not None:
                target_idx = match_idx
                item = dict(queue[match_idx])
            else:
                item = {
                    "id": item_id,
                    "mode": row_dict.get("Mode") or "manual",
                    "format": "short",
                    "status": "ready",
                    "slug": slug,
                    "topic": topic,
                }
        else:
            print("[INFO] No pending rows in Google Sheet; auto-generating a fresh unique topic...")
            auto_item = generate_auto_script(
                {"id": f"item_{len(avoid_topics) + 1:03d}", "mode": "auto_discover", "format": "short"},
                channel_profile,
                avoid_topics=avoid_topics,
            )
            sheet_row_num = append_generated_topic(sheet_id, auto_item["id"], auto_item["topic"], auto_item["slug"])
            item = auto_item

    if item is None:
        target_idx = next(
            (i for i, q in enumerate(queue) if q.get("status") in ("ready", "queued")),
            None,
        )
        if target_idx is None:
            print("[INFO] No 'ready' or 'queued' items left in data/inputs.json.")
            return None
        item = queue[target_idx]

    if not item.get("scenes"):
        print(f"[INFO] Generating 6-scene script for {item['id']} ({item.get('topic', '')})...")
        item = generate_auto_script(item, channel_profile, avoid_topics=avoid_topics)

    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    slug = item.get("slug", item["id"])
    outdir = Path("output") / f"{date_str}_{slug}"
    outdir.mkdir(parents=True, exist_ok=True)

    script_path = outdir / "script.json"
    script_path.write_text(json.dumps(item, indent=2), encoding="utf-8")

    copy_inbox_media(slug, outdir)

    py = sys.executable
    has_custom_media = (
        any((outdir / "scene_videos").glob("*")) if (outdir / "scene_videos").exists() else False
    ) or (
        any((outdir / "scene_images_3d").glob("*")) if (outdir / "scene_images_3d").exists() else False
    )
    if not has_custom_media and os.environ.get("CF_ACCOUNT_ID") and os.environ.get("CF_API_TOKEN"):
        subprocess.run(
            [py, "scripts/cf_storyboard_generator.py", "--script", str(script_path), "--outdir", str(outdir), "--count", "6"],
            check=True,
        )

    subprocess.run([py, "scripts/tts_generator.py", "--script", str(script_path), "--outdir", str(outdir)], check=True)
    write_metadata_txt(item, outdir, channel_profile)
    subprocess.run([py, "scripts/video_assembler.py", "--mode", "short", "--script", str(script_path), "--outdir", str(outdir)], check=True)

    youtube_url = ""
    if not skip_upload:
        up = subprocess.run(
            [py, "scripts/youtube_uploader.py", "--dir", str(outdir), "--privacy", privacy],
            check=True,
            capture_output=True,
            text=True,
        )
        print(up.stdout)
        m = re.search(r"https://youtube\.com/shorts/[A-Za-z0-9_-]+", up.stdout)
        if m:
            youtube_url = m.group(0)

    completed_at = datetime.now(timezone.utc).isoformat()
    item["status"] = "completed"
    item["completed_at"] = completed_at
    item["output_dir"] = str(outdir).replace("\\", "/")
    if youtube_url:
        item["youtube_url"] = youtube_url

    if target_idx is not None:
        queue[target_idx] = item
    else:
        queue.append(item)
    inputs_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    if use_sheets and sheet_row_num is not None:
        mark_row_completed(sheet_id, sheet_row_num, item["id"], slug, youtube_url, completed_at, topic=item.get("topic"))

    print(f"[OK] Autopilot finished for {item['id']} -> {outdir}")
    return outdir


def main() -> None:
    parser = argparse.ArgumentParser(description="Run one YouTube Short production + upload cycle.")
    parser.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    parser.add_argument("--skip-upload", action="store_true")
    args = parser.parse_args()
    run_autopilot(privacy=args.privacy, skip_upload=args.skip_upload)


if __name__ == "__main__":
    main()
