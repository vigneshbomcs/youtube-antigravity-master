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
import urllib.error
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
            for model_name in (
                "gemini-4-hydrogen",
                "gemini-3.8-flash",
                "gemini-3.7-flash",
                "gemini-3.5-flash",
                "gemini-3.5-flash-lite",
                "gemini-3.1-flash-lite",
            ):
                try:
                    res = client.models.generate_content(model=model_name, contents=prompt)
                    raw = (getattr(res, "text", None) or "").strip()
                    if raw.startswith("```"):
                        raw = raw.strip("`").lstrip("json").strip()
                    prompts = json.loads(raw)
                    if isinstance(prompts, list) and len(prompts) >= count:
                        print(f"[INFO] Storyboard prompts crafted via {model_name}")
                        return [str(p) for p in prompts[:count]]
                except Exception as model_exc:
                    print(f"[WARN] Storyboard model {model_name} unavailable: {str(model_exc)[:120]}")
                    continue
        except Exception as exc:
            print(f"[WARN] Storyboard prompt fallback used: {exc}")

    # Deterministic fallback: 2 visual-only variations per scene (avoid quoting narration so Flux never renders text)
    out: List[str] = []
    angles = ["wide establishing shot", "close-up expressive character reaction shot"]
    topic_clean = script_data.get("topic", "human psychology").split(":")[0]
    for idx in range(count):
        sc = scenes[min(len(scenes) - 1, idx // 2)] if scenes else {"phase": topic_clean}
        phase = sc.get("phase", topic_clean).replace("/", " ")
        angle = angles[idx % 2]
        out.append(
            f"Pixar-style 3D animated movie frame, 9:16 vertical, {angle} showing {topic_clean}, {phase} mood, "
            "warm cinematic lighting, shallow depth of field, pure artwork without any subtitles or letters"
        )
    return out


def generate_pollinations_image(prompt: str, seed: int = 42) -> bytes:
    """Zero-quota free backup image generator when Cloudflare 10,000 neurons/day limit is reached."""
    import urllib.parse

    clean = prompt[:240].strip()
    q = urllib.parse.quote(clean, safe="")
    url = f"https://image.pollinations.ai/prompt/{q}?width=768&height=1344&nologo=true&seed={seed}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
        if len(data) < 5000:
            raise RuntimeError(f"Pollinations returned tiny image ({len(data)} bytes)")
        return data


def generate_cf_image(account_id: str, api_token: str, prompt: str, model: str = "@cf/black-forest-labs/flux-1-schnell") -> bytes:
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"
    safe_fallbacks = [
        prompt[:220],
        "Pixar-style 3D animated movie still, 9:16 vertical, thoughtful character in warm golden cinematic lighting, shallow depth of field, no text",
    ]
    last_err: Exception = RuntimeError("Unknown Cloudflare AI error")
    for candidate in safe_fallbacks:
        payload = json.dumps({"prompt": candidate, "steps": 4}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            method="POST",
            headers={
                "Authorization": f"Bearer {api_token}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            b64_img = (data.get("result") or {}).get("image")
            if b64_img:
                return base64.b64decode(b64_img)
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="ignore")[:200]
            print(f"[WARN] CF image 400/err ({exc.code}): {err_body}")
            last_err = exc
            if exc.code in (402, 429):
                break

    # Automatic free backup when Cloudflare daily neuron quota is exhausted
    print("[INFO] Cloudflare unavailable/quota reached — switching to backup image provider (Pollinations.ai)...")
    seed = abs(hash(prompt)) % 100000
    for attempt in range(2):
        try:
            return generate_pollinations_image(prompt if attempt == 0 else safe_fallbacks[1], seed=seed + attempt)
        except Exception as p_exc:
            print(f"[WARN] Pollinations backup attempt {attempt + 1} failed: {p_exc}")
            last_err = p_exc
    raise last_err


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
