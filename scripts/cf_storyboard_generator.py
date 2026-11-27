#!/usr/bin/env python3
"""
cf_storyboard_generator.py
Generates 12 cohesive 9:16 Pixar-style 3D storyboard images using Cloudflare Workers AI
(@cf/black-forest-labs/flux-1-schnell) on the free daily tier (10,000 neurons/day).
Saves 01.jpg .. 12.jpg into <outdir>/scene_images_3d/ for fast-cut 2.5-3s assembly.
"""

import argparse
import base64
import json
import os
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv


def craft_storyboard_prompts(script_data: Dict[str, Any], count: int = 12) -> List[str]:
    """Uses gemini-4-hydrogen to expand scenes into `count` sequential 3D storyboard prompts."""
    scenes = script_data.get("scenes", [])
    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key and scenes:
        try:
            from google import genai

            client = genai.Client(api_key=api_key)
            story = "\n".join(f"{i + 1}. {s['narration']}" for i, s in enumerate(scenes))
            prompt = (
                f"Create exactly {count} sequential visual storyboard image prompts (2 per story beat) "
                "for a 9:16 vertical Pixar-style 3D animated Short based on this narration:\n\n"
                f"{story}\n\n"
                "Rules:\n"
                "- Consistent Pixar-style 3D animated movie look, warm cinematic lighting, expressive characters.\n"
                "- Each prompt must show a distinct moment/angle so visuals never repeat.\n"
                "- Max 28 words per prompt. No on-screen text, no watermarks.\n"
                f"Return ONLY a JSON array of {count} strings."
            )
            res = client.interactions.create(model="gemini-4-hydrogen", input=prompt)
            raw = (res.output_text or "").strip()
            if raw.startswith("```"):
                raw = raw.strip("`").lstrip("json").strip()
            prompts = json.loads(raw)
            if isinstance(prompts, list) and len(prompts) >= count:
                return [str(p) for p in prompts[:count]]
        except Exception as exc:
            print(f"[WARN] Storyboard prompt fallback used: {exc}")

    # Deterministic fallback: 2 variations per scene
    out: List[str] = []
    angles = ["wide establishing shot", "close-up expressive reaction shot"]
    for idx in range(count):
        sc = scenes[min(len(scenes) - 1, idx // 2)] if scenes else {"narration": script_data.get("topic", "psychology")}
        angle = angles[idx % 2]
        out.append(
            f"Pixar-style 3D animated movie still, 9:16 vertical, {angle} illustrating: {sc['narration']}. "
            "Warm cinematic lighting, shallow depth of field, no text."
        )
    return out


def generate_cf_image(account_id: str, api_token: str, prompt: str, model: str = "@cf/black-forest-labs/flux-1-schnell") -> bytes:
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"
    payload = json.dumps({
        "prompt": prompt,
        "num_steps": 4,
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    b64_img = (data.get("result") or {}).get("image")
    if not b64_img:
        raise RuntimeError(f"Cloudflare AI did not return an image: {data}")
    return base64.b64decode(b64_img)


def generate_storyboard(script_path: Path, outdir: Path, count: int = 12, overwrite: bool = False) -> List[Path]:
    load_dotenv()
    account_id = os.environ.get("CF_ACCOUNT_ID", "").strip()
    api_token = os.environ.get("CF_API_TOKEN", "").strip()
    if not account_id or not api_token:
        raise RuntimeError("Missing CF_ACCOUNT_ID or CF_API_TOKEN environment variables.")

    script_data = json.loads(script_path.read_text(encoding="utf-8"))
    img_dir = outdir / "scene_images_3d"
    img_dir.mkdir(parents=True, exist_ok=True)

    prompts = craft_storyboard_prompts(script_data, count=count)
    saved: List[Path] = []
    for idx, p_text in enumerate(prompts, start=1):
        out_path = img_dir / f"{idx:02d}_shot.jpg"
        if out_path.exists() and not overwrite:
            saved.append(out_path)
            continue
        print(f"[{idx}/{len(prompts)}] Generating {out_path.name} via Cloudflare Workers AI...")
        img_bytes = generate_cf_image(account_id, api_token, p_text)
        out_path.write_bytes(img_bytes)
        saved.append(out_path)

    print(f"[OK] Generated {len(saved)} storyboard frames in {img_dir}")
    return saved


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate fast-cut 3D storyboard images with Cloudflare Workers AI")
    parser.add_argument("--script", required=True)
    parser.add_argument("--outdir", required=True)
    parser.add_argument("--count", type=int, default=12)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    generate_storyboard(Path(args.script), Path(args.outdir), count=args.count, overwrite=args.overwrite)


if __name__ == "__main__":
    main()
