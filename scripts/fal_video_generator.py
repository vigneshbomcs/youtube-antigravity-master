#!/usr/bin/env python3
"""
fal_video_generator.py
Generates 9:16 Pixar-style 3D animated scene clips (.mp4) using Fal.ai (`fal_client`)
and saves them into <outdir>/scene_videos/ for video_assembler.py.
Uses GEMINI_API_KEY (gemini-4-hydrogen) to craft vivid visual prompts from script.json.
"""

import argparse
import json
import os
import urllib.request
from pathlib import Path
from typing import Dict, List

import fal_client
from dotenv import load_dotenv


def craft_visual_prompts(scenes: List[Dict[str, str]]) -> List[str]:
    """Uses gemini-4-hydrogen to turn scene narrations into 9:16 Pixar-style 3D video prompts."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return [
            (
                f"Pixar-style 3D animated cinematic short film scene, 9:16 vertical, "
                f"expressive 3D character illustrating: {s['narration']}. "
                f"Warm cinematic lighting, shallow depth of field, smooth camera motion, no text."
            )
            for s in scenes
        ]

    from google import genai

    client = genai.Client(api_key=api_key)
    numbered = "\n".join(
        f"{i + 1}. [{s.get('phase', '')}] {s['narration']}" for i, s in enumerate(scenes)
    )
    prompt = (
        "Convert each narration line below into a concise, vivid 1-sentence 9:16 vertical "
        "Pixar-style 3D animated movie scene prompt (max 35 words each). Include character "
        "action, warm cinematic lighting, shallow depth of field, and smooth camera motion. "
        "No on-screen text or watermarks. Return ONLY a JSON array of strings.\n\n"
        f"{numbered}"
    )
    try:
        res = client.interactions.create(model="gemini-4-hydrogen", input=prompt)
        raw = (res.output_text or "").strip()
        if raw.startswith("```"):
            raw = raw.strip("`").lstrip("json").strip()
        prompts = json.loads(raw)
        if isinstance(prompts, list) and len(prompts) == len(scenes):
            return [str(p) for p in prompts]
    except Exception as exc:
        print(f"[WARN] Prompt crafting fallback used: {exc}")

    return [
        (
            f"Pixar-style 3D animated cinematic short film scene, 9:16 vertical: {s['narration']}. "
            f"Warm lighting, shallow depth of field, smooth camera motion, no text."
        )
        for s in scenes
    ]


def generate_scene_videos(
    outdir: Path,
    model: str = "fal-ai/wan/v2.1/1.3b/text-to-video",
    aspect_ratio: str = "9:16",
    overwrite: bool = False,
) -> List[Path]:
    load_dotenv()
    if not os.environ.get("FAL_KEY"):
        raise RuntimeError(
            "Missing FAL_KEY. Sign up at https://fal.ai, create an API key, and add FAL_KEY=... to .env"
        )

    script_path = outdir / "script.json"
    if not script_path.exists():
        raise FileNotFoundError(f"Missing {script_path}")

    script_data = json.loads(script_path.read_text(encoding="utf-8"))
    scenes = script_data.get("scenes", [])
    if not scenes:
        raise ValueError("No scenes found in script.json")

    vid_dir = outdir / "scene_videos"
    vid_dir.mkdir(parents=True, exist_ok=True)

    prompts = craft_visual_prompts(scenes)
    saved: List[Path] = []

    for idx, (scene, v_prompt) in enumerate(zip(scenes, prompts)):
        scene_id = scene.get("id", f"scene_{idx}")
        out_path = vid_dir / f"{idx + 1:02d}_{scene_id}.mp4"
        if out_path.exists() and not overwrite:
            print(f"[SKIP] {out_path.name} already exists")
            saved.append(out_path)
            continue

        print(f"[{idx + 1}/{len(scenes)}] Generating {out_path.name} via {model}...")
        print(f"    Prompt: {v_prompt}")
        result = fal_client.subscribe(
            model,
            arguments={
                "prompt": v_prompt,
                "aspect_ratio": aspect_ratio,
            },
            with_logs=False,
        )
        video_url = (result.get("video") or {}).get("url")
        if not video_url:
            raise RuntimeError(f"Unexpected Fal.ai response for {out_path.name}: {result}")

        urllib.request.urlretrieve(video_url, str(out_path))
        print(f"[OK] Saved {out_path}")
        saved.append(out_path)

    return saved


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate 9:16 3D animated scene clips using Fal.ai")
    parser.add_argument("--outdir", required=True, help="Output folder containing script.json")
    parser.add_argument("--model", default="fal-ai/wan/v2.1/1.3b/text-to-video", help="Fal.ai video model ID")
    parser.add_argument("--aspect-ratio", default="9:16")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    generate_scene_videos(
        outdir=Path(args.outdir),
        model=args.model,
        aspect_ratio=args.aspect_ratio,
        overwrite=args.overwrite,
    )


if __name__ == "__main__":
    main()
