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


def _clean_search_query(prompt: str) -> str:
    """Extracts 3-5 clean visual keywords from a storyboard prompt for stock fallback."""
    import re

    stop = {
        "pixar", "style", "animated", "movie", "frame", "vertical", "wide", "establishing",
        "shot", "close", "up", "expressive", "character", "reaction", "warm", "cinematic",
        "lighting", "shallow", "depth", "field", "pure", "artwork", "without", "any",
        "subtitles", "letters", "text", "watermarks", "showing", "mood", "still", "golden",
        "with", "from", "that", "this", "into", "over", "under", "about", "your", "their",
        "they", "them", "what", "when", "where", "which", "while", "more", "most", "very",
    }
    words = [w for w in re.findall(r"[a-zA-Z]{3,}", prompt.lower()) if w not in stop]
    return " ".join(words[:4]) or "human mind lifestyle calm"


def generate_aihorde_image(prompt: str, max_wait_sec: int = 90) -> bytes:
    """Free community AI image generator (AI Horde) when Cloudflare daily quota is exhausted."""
    import time

    headers = {
        "apikey": os.environ.get("AI_HORDE_API_KEY", "0000000000"),
        "Client-Agent": "antigravity-yt-pipeline:1.0:vignesh",
        "Content-Type": "application/json",
    }
    payload = json.dumps({
        "prompt": prompt[:240],
        "params": {"width": 512, "height": 896, "steps": 18, "n": 1, "karras": True},
        "nsfw": False,
        "censor_nsfw": True,
        "r2": True,
    }).encode("utf-8")
    req = urllib.request.Request("https://aihorde.net/api/v2/generate/async", data=payload, method="POST", headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        job_id = json.loads(resp.read().decode("utf-8"))["id"]

    deadline = time.time() + max_wait_sec
    while time.time() < deadline:
        time.sleep(5)
        creq = urllib.request.Request(f"https://aihorde.net/api/v2/generate/check/{job_id}", headers=headers)
        with urllib.request.urlopen(creq, timeout=15) as cresp:
            status = json.loads(cresp.read().decode("utf-8"))
        if status.get("done"):
            sreq = urllib.request.Request(f"https://aihorde.net/api/v2/generate/status/{job_id}", headers=headers)
            with urllib.request.urlopen(sreq, timeout=15) as sresp:
                gens = json.loads(sresp.read().decode("utf-8")).get("generations") or []
            if gens and gens[0].get("img"):
                ireq = urllib.request.Request(gens[0]["img"], headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(ireq, timeout=30) as iresp:
                    return iresp.read()
            break
        if status.get("faulted") or (status.get("wait_time") or 0) > max_wait_sec:
            raise RuntimeError(f"AI Horde queue too long (wait={status.get('wait_time')}s)")
    raise RuntimeError("AI Horde timed out")


def generate_openverse_image(prompt: str, seed: int = 0) -> bytes:
    """Zero-quota Creative Commons stock photo fallback (Openverse API) resized to 9:16 JPEG."""
    import io
    import urllib.parse
    from PIL import Image, ImageOps

    queries = [_clean_search_query(prompt), "psychology brain focus lifestyle", "minimal nature calm"]
    for q in queries:
        url = f"https://api.openverse.org/v1/images/?q={urllib.parse.quote(q)}&page_size=10&mature=false"
        req = urllib.request.Request(url, headers={"User-Agent": "AntigravityYT/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                results = json.loads(resp.read().decode("utf-8")).get("results") or []
        except Exception:
            continue
        if not results:
            continue
        for offset in range(min(5, len(results))):
            item = results[(seed + offset) % len(results)]
            img_url = item.get("url") or item.get("thumbnail")
            if not img_url:
                continue
            try:
                ireq = urllib.request.Request(img_url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(ireq, timeout=20) as iresp:
                    raw = iresp.read()
                if len(raw) < 8000:
                    continue
                img = Image.open(io.BytesIO(raw)).convert("RGB")
                img = ImageOps.fit(img, (768, 1344), method=Image.Resampling.LANCZOS)
                buf = io.BytesIO()
                img.save(buf, format="JPEG", quality=90)
                return buf.getvalue()
            except Exception:
                continue
    raise RuntimeError("Openverse fallback could not fetch an image")


def generate_cf_image(account_id: str, api_token: str, prompt: str, model: str = "@cf/black-forest-labs/flux-1-schnell") -> bytes:
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"
    safe_fallbacks = [
        prompt[:220],
        "Pixar-style 3D animated movie still, 9:16 vertical, thoughtful character in warm golden cinematic lighting, shallow depth of field, no text",
    ]
    last_err: Exception = RuntimeError("Unknown Cloudflare AI error")
    for candidate in safe_fallbacks:
        payload = json.dumps({"prompt": candidate, "steps": 4, "width": 576, "height": 1024}).encode("utf-8")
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

    # Tier 2 backup: AI Horde (free community AI) when Cloudflare daily neuron quota is exhausted
    print("[INFO] Cloudflare quota reached — trying AI Horde free backup...")
    try:
        return generate_aihorde_image(prompt, max_wait_sec=75)
    except Exception as h_exc:
        print(f"[WARN] AI Horde backup skipped/failed: {h_exc}")
        last_err = h_exc

    # Tier 3 backup: Openverse Creative Commons high-res imagery (instant, zero quota)
    print("[INFO] Switching to Openverse zero-quota visual backup...")
    seed = abs(hash(prompt)) % 100
    return generate_openverse_image(prompt, seed=seed)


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
