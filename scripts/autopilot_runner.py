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
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv


def generate_auto_script(item: Dict[str, Any], channel_profile: Dict[str, Any]) -> Dict[str, Any]:
    """Uses gemini-4-hydrogen to generate a 6-scene Short script when an item has no scenes."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is required for auto_discover items without pre-written scenes.")

    from google import genai

    client = genai.Client(api_key=api_key)
    pillars = item.get("discovery_parameters", {}).get("topic_pillars", [channel_profile.get("niche", "Psychology")])
    prompt = (
        f"You are writing a 45-50 second YouTube Short for the channel '{channel_profile.get('selected_name', 'Dopamine & Digital')}'.\n"
        f"Topic pillars: {pillars}\n"
        f"Audience rule: {channel_profile.get('audience_rule', 'Plain English + real science.')}\n\n"
        "Return ONLY valid JSON with keys:\n"
        '{"slug": "short_snake_case_slug", "topic": "...", "psych_principle": "...", '
        '"title_variants": ["Title A", "Title B", "Title C"], '
        '"scenes": ['
        '{"id": "hook", "phase": "SHORT UPPERCASE BADGE", "narration": "1-2 punchy sentences", "highlight_color": "#FF3366"}, '
        '{"id": "fact_1", "phase": "...", "narration": "...", "highlight_color": "#00F5D4"}, '
        '{"id": "fact_2", "phase": "...", "narration": "...", "highlight_color": "#CCFF00"}, '
        '{"id": "fact_3", "phase": "...", "narration": "...", "highlight_color": "#FF3366"}, '
        '{"id": "fix", "phase": "...", "narration": "...", "highlight_color": "#00F5D4"}, '
        '{"id": "cta", "phase": "DOPAMINE & DIGITAL", "narration": "Follow Dopamine & Digital for daily psychology facts.", "highlight_color": "#CCFF00"}'
        "]}"
    )
    res = client.interactions.create(model="gemini-4-hydrogen", input=prompt)
    raw = (res.output_text or "").strip()
    if raw.startswith("```"):
        raw = raw.strip("`").lstrip("json").strip()
    generated = json.loads(raw)

    merged = dict(item)
    merged["slug"] = generated.get("slug", item.get("slug", "auto_short"))
    merged["topic"] = generated.get("topic", "Psychology Fact")
    merged["psych_principle"] = generated.get("psych_principle", "Behavioral Psychology")
    merged["title_variants"] = generated.get("title_variants", [merged["topic"]])
    merged["scenes"] = generated["scenes"]
    merged.setdefault("voice", channel_profile.get("default_voice", "en-US-ChristopherNeural"))
    merged.setdefault("rate", channel_profile.get("default_rate", "+2%"))
    return merged


def write_metadata_txt(script_data: Dict[str, Any], outdir: Path, channel_profile: Dict[str, Any]) -> None:
    meta_path = outdir / "metadata.txt"
    if meta_path.exists():
        return

    titles = script_data.get("title_variants") or [script_data.get("topic", "Dopamine & Digital Short")]
    t1 = titles[0]
    t2 = titles[1] if len(titles) > 1 else t1
    t3 = titles[2] if len(titles) > 2 else t1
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

#shorts #psychology #dopamine #brainscience #mindset #dopamineanddigital

3. YOUTUBE STUDIO TAGS (COMMA-SEPARATED)
--------------------------------------------------------------------
dopamine and digital, psychology facts, brain science, neuroscience, mindset, human behavior, mental health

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

    target_idx = next(
        (i for i, item in enumerate(queue) if item.get("status") in ("ready", "queued")),
        None,
    )
    if target_idx is None:
        print("[INFO] No 'ready' or 'queued' items left in data/inputs.json.")
        return None

    item = queue[target_idx]
    if not item.get("scenes"):
        print(f"[INFO] Auto-generating script for {item['id']}...")
        item = generate_auto_script(item, channel_profile)

    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    slug = item.get("slug", item["id"])
    outdir = Path("output") / f"{date_str}_{slug}"
    outdir.mkdir(parents=True, exist_ok=True)

    script_path = outdir / "script.json"
    script_path.write_text(json.dumps(item, indent=2), encoding="utf-8")

    copy_inbox_media(slug, outdir)

    py = sys.executable
    subprocess.run([py, "scripts/tts_generator.py", "--script", str(script_path), "--outdir", str(outdir)], check=True)
    write_metadata_txt(item, outdir, channel_profile)
    subprocess.run([py, "scripts/video_assembler.py", "--mode", "short", "--script", str(script_path), "--outdir", str(outdir)], check=True)

    if not skip_upload:
        subprocess.run([py, "scripts/youtube_uploader.py", "--dir", str(outdir), "--privacy", privacy], check=True)

    item["status"] = "completed"
    item["completed_at"] = datetime.now(timezone.utc).isoformat()
    item["output_dir"] = str(outdir).replace("\\", "/")
    queue[target_idx] = item
    inputs_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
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
