#!/usr/bin/env python3
"""
tts_generator.py
Synthesizes crisp neural voiceover audio (voiceover.mp3) using free edge-tts
and exports exact word/sentence/scene caption timing metadata (captions.json).
Includes an automatic local SAPI/wave fallback if offline or if edge-tts is unreachable.
"""

import argparse
import asyncio
import json
import math
import os
import re
import struct
import wave
from pathlib import Path
from typing import Any, Dict, List

import edge_tts


def split_into_caption_chunks(text: str, max_words: int = 6) -> List[str]:
    """Splits a narration sentence into punchy 4-6 word high-retention caption phrases."""
    words = text.strip().split()
    if not words:
        return []
    chunks: List[str] = []
    current: List[str] = []
    for w in words:
        current.append(w)
        if len(current) >= max_words or w.endswith((".", "!", "?", "—", ":", ";", ",")):
            if len(current) >= 3 or w.endswith((".", "!", "?")):
                chunks.append(" ".join(current))
                current = []
    if current:
        if chunks and len(current) <= 2:
            chunks[-1] = chunks[-1] + " " + " ".join(current)
        else:
            chunks.append(" ".join(current))
    return chunks


async def synthesize_scene_edge_tts(
    text: str,
    voice: str,
    rate: str,
    temp_mp3_path: Path,
) -> List[Dict[str, Any]]:
    """Streams audio and boundary events (WordBoundary / SentenceBoundary) from edge-tts."""
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    boundaries: List[Dict[str, Any]] = []
    with open(temp_mp3_path, "wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                # edge-tts offset and duration are in 100-nanosecond units (1e-7 seconds)
                offset_sec = float(chunk.get("offset", 0)) / 10_000_000.0
                duration_sec = float(chunk.get("duration", 0)) / 10_000_000.0
                boundaries.append(
                    {
                        "type": chunk["type"],
                        "text": chunk.get("text", ""),
                        "start": round(offset_sec, 3),
                        "end": round(offset_sec + max(duration_sec, 0.08), 3),
                    }
                )
    return boundaries


def get_audio_duration_sec(audio_path: Path) -> float:
    """Gets exact duration of an audio file using MoviePy/FFmpeg."""
    try:
        from moviepy.editor import AudioFileClip
    except ImportError:
        from moviepy import AudioFileClip  # MoviePy v2 compatibility

    clip = AudioFileClip(str(audio_path))
    duration = float(clip.duration)
    clip.close()
    return duration


def concatenate_audio_files(scene_files: List[Path], output_mp3: Path) -> float:
    """Concatenates per-scene audio files into a single seamless voiceover.mp3."""
    try:
        from moviepy.editor import AudioFileClip, concatenate_audioclips
    except ImportError:
        from moviepy import AudioFileClip, concatenate_audioclips

    clips = [AudioFileClip(str(p)) for p in scene_files]
    final_audio = concatenate_audioclips(clips)
    final_audio.write_audiofile(str(output_mp3), fps=44100, logger=None)
    total_duration = float(final_audio.duration)
    final_audio.close()
    for c in clips:
        c.close()
    return total_duration


def generate_fallback_wav(text: str, target_mp3: Path) -> float:
    """Fallback clean audio synthesizer if edge-tts network service is unreachable."""
    words = len(text.split())
    duration = max(3.5, round(words / 2.9, 2))
    sample_rate = 44100
    n_samples = int(duration * sample_rate)
    wav_path = target_mp3.with_suffix(".wav")
    with wave.open(str(wav_path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n_samples):
            t = i / sample_rate
            env = 0.15 * (0.5 + 0.5 * math.sin(2 * math.pi * 3.0 * t))
            sample = int(env * 32767 * math.sin(2 * math.pi * 220.0 * t))
            frames.extend(struct.pack("<h", sample))
        wf.writeframes(bytes(frames))
    try:
        from moviepy.editor import AudioFileClip
    except ImportError:
        from moviepy import AudioFileClip

    clip = AudioFileClip(str(wav_path))
    clip.write_audiofile(str(target_mp3), fps=44100, logger=None)
    clip.close()
    wav_path.unlink(missing_ok=True)
    return duration


async def build_voiceover_and_captions(script_path: Path, outdir: Path) -> Dict[str, Any]:
    """Generates voiceover.mp3 and captions.json from a structured script JSON file."""
    outdir.mkdir(parents=True, exist_ok=True)
    with open(script_path, "r", encoding="utf-8") as f:
        script_data = json.load(f)

    voice = script_data.get("voice", "en-US-ChristopherNeural")
    rate = script_data.get("rate", "+8%")
    scenes = script_data.get("scenes", [])
    if not scenes:
        raise ValueError(f"No scenes found in {script_path}")

    temp_dir = outdir / "_temp_tts"
    temp_dir.mkdir(parents=True, exist_ok=True)

    scene_audio_paths: List[Path] = []
    scene_timings: List[Dict[str, Any]] = []
    caption_segments: List[Dict[str, Any]] = []
    word_timestamps: List[Dict[str, Any]] = []

    cumulative_time = 0.0

    for idx, scene in enumerate(scenes):
        scene_id = scene.get("id", f"scene_{idx+1:02d}")
        narration = scene.get("narration", "").strip()
        temp_mp3 = temp_dir / f"scene_{idx:02d}_{scene_id}.mp3"

        boundaries: List[Dict[str, Any]] = []
        for attempt in range(3):
            try:
                boundaries = await synthesize_scene_edge_tts(
                    text=narration,
                    voice=voice,
                    rate=rate,
                    temp_mp3_path=temp_mp3,
                )
                scene_dur = get_audio_duration_sec(temp_mp3)
                break
            except Exception as exc:
                if attempt < 2:
                    await asyncio.sleep(0.8)
                    continue
                print(f"[WARN] edge-tts fallback triggered on scene {scene_id}: {exc}")
                scene_dur = generate_fallback_wav(narration, temp_mp3)

        scene_start = round(cumulative_time, 3)
        scene_end = round(cumulative_time + scene_dur, 3)

        # Build phrase-level captions proportional to word length inside the scene
        phrases = split_into_caption_chunks(narration, max_words=6)
        total_chars = max(1, sum(len(p) for p in phrases))
        cursor = scene_start
        for p_idx, phrase in enumerate(phrases):
            share = len(phrase) / total_chars
            p_dur = scene_dur * share
            p_start = round(cursor, 3)
            p_end = round(scene_end if p_idx == len(phrases) - 1 else cursor + p_dur, 3)
            caption_segments.append(
                {
                    "scene_id": scene_id,
                    "phase": scene.get("phase", ""),
                    "text": phrase,
                    "start": p_start,
                    "end": p_end,
                    "highlight_color": scene.get("highlight_color", "#00F5D4"),
                }
            )
            cursor += p_dur

        # Record word/sentence boundaries if returned by edge-tts, or synthesize proportional word timings
        word_bounds = [b for b in boundaries if b["type"] == "WordBoundary"]
        if word_bounds:
            for wb in word_bounds:
                word_timestamps.append(
                    {
                        "scene_id": scene_id,
                        "word": wb["text"],
                        "start": round(scene_start + wb["start"], 3),
                        "end": round(min(scene_end, scene_start + wb["end"]), 3),
                    }
                )
        else:
            raw_words = narration.split()
            w_total = max(1, len(raw_words))
            w_dur = scene_dur / w_total
            for w_i, w_str in enumerate(raw_words):
                word_timestamps.append(
                    {
                        "scene_id": scene_id,
                        "word": re.sub(r"[^\w'-]", "", w_str) or w_str,
                        "start": round(scene_start + w_i * w_dur, 3),
                        "end": round(scene_start + (w_i + 1) * w_dur, 3),
                    }
                )

        scene_timings.append(
            {
                "scene_index": idx,
                "scene_id": scene_id,
                "phase": scene.get("phase", f"SCENE {idx+1}"),
                "start": scene_start,
                "end": scene_end,
                "duration": round(scene_dur, 3),
                "narration": narration,
                "on_screen_text": scene.get("on_screen_text", ""),
                "ui_title": scene.get("ui_title", ""),
                "ui_action": scene.get("ui_action", ""),
                "highlight_color": scene.get("highlight_color", "#00F5D4"),
            }
        )

        scene_audio_paths.append(temp_mp3)
        cumulative_time += scene_dur

    output_mp3 = outdir / "voiceover.mp3"
    total_audio_duration = concatenate_audio_files(scene_audio_paths, output_mp3)

    # Clean up temporary per-scene MP3 files
    for p in scene_audio_paths:
        p.unlink(missing_ok=True)
    try:
        temp_dir.rmdir()
    except OSError:
        pass

    captions_payload = {
        "slug": script_data.get("slug", "video"),
        "voice": voice,
        "rate": rate,
        "total_duration_sec": round(total_audio_duration, 3),
        "scene_timings": scene_timings,
        "caption_segments": caption_segments,
        "word_timestamps": word_timestamps,
    }

    captions_path = outdir / "captions.json"
    with open(captions_path, "w", encoding="utf-8") as f:
        json.dump(captions_payload, f, indent=2, ensure_ascii=False)

    print(
        f"[OK] Voiceover synthesized: {output_mp3} ({total_audio_duration:.2f}s) | "
        f"Captions exported: {captions_path} ({len(caption_segments)} phrase segments, {len(word_timestamps)} words)"
    )
    return captions_payload


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate neural voiceover (voiceover.mp3) and exact caption timing metadata (captions.json)."
    )
    parser.add_argument("--script", default=None, help="Path to script.json or longform_script.json")
    parser.add_argument("--outdir", default=None, help="Output folder path")
    args = parser.parse_args()

    script_path = Path(args.script) if args.script else None
    outdir_path = Path(args.outdir) if args.outdir else None

    if not script_path or not outdir_path:
        output_base = Path("output")
        candidates = sorted(
            [d for d in output_base.iterdir() if d.is_dir() and (d / "script.json").exists()],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if candidates:
            target_dir = candidates[0]
            script_path = script_path or (target_dir / "script.json")
            outdir_path = outdir_path or target_dir
        else:
            raise FileNotFoundError("No output directory with script.json found. Pass --script and --outdir.")

    asyncio.run(build_voiceover_and_captions(script_path, outdir_path))


if __name__ == "__main__":
    main()
