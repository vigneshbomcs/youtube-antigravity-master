#!/usr/bin/env python3
"""
longform_higgsfield_assembler.py
Assembles 16:9 widescreen (1920x1080) long-form storytelling videos from
<outdir>/scene_videos/*.mp4, <outdir>/voiceover.mp3, and <outdir>/captions.json.
"""

import argparse
import json
import textwrap
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
from PIL import Image, ImageDraw, ImageFont

try:
    from moviepy.editor import AudioFileClip, CompositeAudioClip, VideoClip, VideoFileClip
except ImportError:
    from moviepy import AudioFileClip, CompositeAudioClip, VideoClip, VideoFileClip

WIDTH = 1920
HEIGHT = 1080


def load_font(size: int) -> ImageFont.FreeTypeFont:
    for c in (
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def ease_out_cubic(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return 1.0 - (1.0 - x) ** 3


def apply_ken_burns_16x9(img: Image.Image, idx: int, s_prog: float) -> Image.Image:
    s_prog = min(1.0, max(0.0, s_prog))
    eased = 0.5 - 0.5 * (1.0 if s_prog == 0 else (-1.0 if s_prog == 1 else __import__("math").cos(__import__("math").pi * s_prog)))
    zoom = (1.03 + 0.10 * eased) if idx % 2 == 0 else (1.13 - 0.10 * eased)
    cw, ch = int(WIDTH / zoom), int(HEIGHT / zoom)
    pan_x = int(28 * (eased - 0.5)) * (1 if idx % 2 == 0 else -1)
    cx = max(0, min(WIDTH - cw, (WIDTH - cw) // 2 + pan_x))
    cy = max(0, min(HEIGHT - ch, (HEIGHT - ch) // 2))
    return img.crop((cx, cy, cx + cw, cy + ch)).resize((WIDTH, HEIGHT), Image.Resampling.BILINEAR)


def sample_chapter_frame(
    idx: int,
    s_prog: float,
    clips: List[Optional[VideoFileClip]],
    images: List[Optional[Image.Image]],
) -> Image.Image:
    if idx < len(clips) and clips[idx] is not None:
        clip = clips[idx]
        vid_dur = max(0.1, float(clip.duration or 5.0))
        sample_t = min(vid_dur - 0.04, max(0.0, s_prog * (vid_dur - 0.04)))
        arr = clip.get_frame(sample_t)
        img = Image.fromarray(arr).convert("RGB")
        if img.size != (WIDTH, HEIGHT):
            scale = max(WIDTH / img.width, HEIGHT / img.height)
            nw, nh = int(round(img.width * scale)), int(round(img.height * scale))
            img = img.resize((nw, nh), Image.Resampling.BILINEAR)
            img = img.crop(((nw - WIDTH) // 2, (nh - HEIGHT) // 2, (nw - WIDTH) // 2 + WIDTH, (nh - HEIGHT) // 2 + HEIGHT))
        return img
    if idx < len(images) and images[idx] is not None:
        return apply_ken_burns_16x9(images[idx], idx, s_prog)
    return Image.new("RGB", (WIDTH, HEIGHT), (12, 14, 20))


def assemble_longform(outdir: Path) -> Path:
    captions_data = json.loads((outdir / "captions.json").read_text(encoding="utf-8"))
    scene_timings: List[Dict[str, Any]] = captions_data["scene_timings"]
    caption_segments: List[Dict[str, Any]] = captions_data["caption_segments"]

    vid_dir = outdir / "scene_videos"
    img_dir = outdir / "scene_images_3d"
    vid_files = sorted([p for p in vid_dir.iterdir() if p.is_file() and p.suffix.lower() in (".mp4", ".mov", ".webm")]) if vid_dir.exists() else []
    img_files = sorted([p for p in img_dir.iterdir() if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]) if img_dir.exists() else []

    if not vid_files and not img_files:
        raise FileNotFoundError(f"No clips or images found in {vid_dir} or {img_dir}")

    clips: List[Optional[VideoFileClip]] = []
    images: List[Optional[Image.Image]] = []
    for idx, s in enumerate(scene_timings):
        prefix = f"{idx + 1:02d}_"
        sid = s.get("scene_id", "")
        vmatch = next((p for p in vid_files if p.name.startswith(prefix) or (sid and sid in p.name)), None)
        imatch = next((p for p in img_files if p.name.startswith(prefix) or (sid and sid in p.name)), None)
        if vmatch:
            clips.append(VideoFileClip(str(vmatch), audio=False))
            images.append(None)
        elif imatch:
            clips.append(None)
            im = Image.open(str(imatch)).convert("RGB")
            scale = max(WIDTH / im.width, HEIGHT / im.height)
            nw, nh = int(round(im.width * scale)), int(round(im.height * scale))
            im = im.resize((nw, nh), Image.Resampling.LANCZOS)
            im = im.crop(((nw - WIDTH) // 2, (nh - HEIGHT) // 2, (nw - WIDTH) // 2 + WIDTH, (nh - HEIGHT) // 2 + HEIGHT))
            images.append(im)
        elif vid_files:
            clips.append(VideoFileClip(str(vid_files[idx % len(vid_files)]), audio=False))
            images.append(None)
        else:
            clips.append(None)
            im = Image.open(str(img_files[idx % len(img_files)])).convert("RGB").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
            images.append(im)

    voice_clip = AudioFileClip(str(outdir / "voiceover.mp3"))
    total_duration = float(voice_clip.duration)

    bg_music_path = Path("assets/dark_ambient_bg.wav")
    if bg_music_path.exists():
        bg_music = AudioFileClip(str(bg_music_path))
        if hasattr(bg_music, "subclipped"):
            # Loop if shorter than long-form narration
            if bg_music.duration < total_duration:
                from moviepy import concatenate_audioclips
                loops = int(total_duration // bg_music.duration) + 1
                bg_music = concatenate_audioclips([bg_music] * loops).subclipped(0, total_duration)
            else:
                bg_music = bg_music.subclipped(0, total_duration)
            bg_music = bg_music.with_volume_scaled(0.14)
            voice_clip = voice_clip.with_volume_scaled(1.15)
        final_audio = CompositeAudioClip([bg_music, voice_clip])
    else:
        final_audio = voice_clip

    font_sub = load_font(46)

    def make_frame(t: float) -> np.ndarray:
        active_idx = 0
        active_scene = scene_timings[0]
        for idx, s in enumerate(scene_timings):
            if s["start"] <= t <= s["end"]:
                active_idx = idx
                active_scene = s
                break
            elif t > s["end"]:
                active_idx = idx
                active_scene = s

        s_dur = max(0.1, active_scene["end"] - active_scene["start"])
        s_elapsed = max(0.0, t - active_scene["start"])
        s_prog = min(1.0, s_elapsed / s_dur)
        frame_pil = sample_chapter_frame(active_idx, s_prog, clips, images)

        trans_dur = 0.40
        if active_idx > 0 and s_elapsed < trans_dur:
            prev_frame = sample_chapter_frame(active_idx - 1, 1.0, clips, images)
            frame_pil = Image.blend(prev_frame, frame_pil, alpha=ease_out_cubic(s_elapsed / trans_dur))

        draw = ImageDraw.Draw(frame_pil, "RGBA")
        active_cap = next((seg for seg in caption_segments if seg["start"] <= t <= seg["end"]), None)
        if active_cap:
            text_str = active_cap["text"].strip()
            words = text_str.split()
            p_dur = max(0.1, active_cap["end"] - active_cap["start"])
            p_time = min(p_dur, max(0.0, t - active_cap["start"]))
            active_w_idx = min(len(words) - 1, int((p_time / p_dur) * len(words)))

            lines = textwrap.wrap(text_str, width=48)
            line_h = 58
            y_cursor = HEIGHT - 110 - (len(lines) * line_h) // 2
            w_counter = 0
            for line in lines:
                lwords = line.split()
                widths = [draw.textbbox((0, 0), w, font=font_sub)[2] for w in lwords]
                total_w = sum(widths) + max(0, len(lwords) - 1) * 14
                x_cursor = (WIDTH - total_w) // 2
                for w, ww in zip(lwords, widths):
                    col = (255, 214, 70) if w_counter == active_w_idx else (255, 255, 255)
                    for ox, oy in [(-2, -2), (2, -2), (-2, 2), (2, 2), (0, 3)]:
                        draw.text((x_cursor + ox, y_cursor + oy), w, font=font_sub, fill=(0, 0, 0, 235))
                    draw.text((x_cursor, y_cursor), w, font=font_sub, fill=col)
                    x_cursor += ww + 14
                    w_counter += 1
                y_cursor += line_h

        return np.array(frame_pil)

    video_clip = VideoClip(make_frame, duration=total_duration)
    video_clip = video_clip.with_audio(final_audio) if hasattr(video_clip, "with_audio") else video_clip.set_audio(final_audio)
    out_path = outdir / "final_video_16x9.mp4"
    video_clip.write_videofile(
        str(out_path),
        fps=30,
        codec="libx264",
        audio_codec="aac",
        preset="faster",
        threads=4,
        logger=None,
    )
    video_clip.close()
    voice_clip.close()
    for c in clips:
        if c is not None:
            c.close()
    print(f"[OK] 16:9 Long-Form Video assembled: {out_path}")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Assemble 16:9 Higgsfield long-form story")
    parser.add_argument("--outdir", required=True)
    args = parser.parse_args()
    assemble_longform(Path(args.outdir))


if __name__ == "__main__":
    main()
