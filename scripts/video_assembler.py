#!/usr/bin/env python3
"""
video_assembler.py (Cinematic Dark Psychology Edition - Dynamic Motion)
Renders high-retention 9:16 vertical Shorts matching the aesthetic of viral psychology channels:
- Per-scene custom related imagery (from <outdir>/scene_images/) with 0.4s smooth crossfade transitions
- Alternating multi-axis Ken Burns drift (zoom-in / zoom-out + diagonal pan)
- Floating luminous micro-particles & kinetic equalizer wave bars
- Animated ease-out scene phase badges using per-scene highlight colors
- Centered bold animated captions with pop-in bounce & active-word neon pill highlighting
- Integrated dark ambient music bed under deep neural voiceover
"""

import argparse
import json
import math
import textwrap
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

try:
    from moviepy.editor import AudioFileClip, CompositeAudioClip, VideoClip, VideoFileClip
except ImportError:
    from moviepy import AudioFileClip, CompositeAudioClip, VideoClip, VideoFileClip  # MoviePy v2 compatibility


WIDTH = 1080
HEIGHT = 1920

COLOR_BG = (10, 11, 15)
COLOR_WHITE = (255, 255, 255)
COLOR_LIME = (204, 255, 0)      # #CCFF00
COLOR_CYAN = (0, 245, 212)      # #00F5D4
COLOR_CRIMSON = (255, 51, 102)  # #FF3366
COLOR_MUTED = (160, 170, 185)


def hex_to_rgb(hex_str: str, default: Tuple[int, int, int] = COLOR_LIME) -> Tuple[int, int, int]:
    try:
        h = hex_str.strip().lstrip("#")
        if len(h) == 6:
            return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except Exception:
        pass
    return default


def ease_out_cubic(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return 1.0 - (1.0 - x) ** 3


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = [
        "C:/Windows/Fonts/montserrat-extrabold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/calibrib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def format_mm_ss(seconds: float) -> str:
    total = max(0, int(round(seconds)))
    return f"{total // 60:02d}:{total % 60:02d}"


def get_vignette_mask(w: int, h: int) -> Image.Image:
    """Creates a soft dark vignette around the edges to focus viewer eyes on center captions."""
    mask = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse([(int(w * 0.04), int(h * 0.10)), (int(w * 0.96), int(h * 0.90))], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(120))
    arr = 255 - np.array(mask)
    return Image.fromarray(arr.astype(np.uint8))


def apply_ken_burns(bg_raw: Image.Image, scene_idx: int, s_prog: float, t: float = 0.0) -> Image.Image:
    """Alternating zoom-in / zoom-out, diagonal pan, and subtle camera breathing."""
    s_prog = min(1.0, max(0.0, s_prog))
    # Smooth ease-in-out progress + subtle organic camera float
    eased = 0.5 - 0.5 * math.cos(math.pi * s_prog)
    breath_x = int(8 * math.sin(t * 1.3 + scene_idx))
    breath_y = int(10 * math.cos(t * 1.1 + scene_idx * 0.7))

    if scene_idx % 2 == 0:
        zoom = 1.04 + 0.14 * eased
        pan_x = int(34 * (eased - 0.5)) + breath_x
        pan_y = int(38 * (eased - 0.5)) + breath_y
    else:
        zoom = 1.18 - 0.14 * eased
        pan_x = int(-34 * (eased - 0.5)) + breath_x
        pan_y = int(-36 * (eased - 0.5)) + breath_y

    # Subtle zoom-punch settle on the first 0.28s of each scene
    if s_prog < 0.08:
        punch = (1.0 - ease_out_cubic(s_prog / 0.08)) * 0.05
        zoom += punch

    crop_w = max(1, int(WIDTH / zoom))
    crop_h = max(1, int(HEIGHT / zoom))
    crop_x = max(0, min(WIDTH - crop_w, (WIDTH - crop_w) // 2 + pan_x))
    crop_y = max(0, min(HEIGHT - crop_h, (HEIGHT - crop_h) // 2 + pan_y))

    return bg_raw.crop((crop_x, crop_y, crop_x + crop_w, crop_y + crop_h)).resize(
        (WIDTH, HEIGHT), Image.Resampling.BILINEAR
    )


def get_scene_frame(
    scene_idx: int,
    s_elapsed: float,
    s_prog: float,
    t: float,
    bg_images: List[Image.Image],
    bg_videos: Optional[List[Optional[VideoFileClip]]],
) -> Image.Image:
    """Returns a 1080x1920 PIL frame from a scene's .mp4 clip if available, else Ken Burns over its image."""
    if bg_videos and scene_idx < len(bg_videos) and bg_videos[scene_idx] is not None:
        clip = bg_videos[scene_idx]
        vid_dur = max(0.1, float(clip.duration or 5.0))
        sample_t = min(vid_dur - 0.04, s_elapsed % vid_dur)
        arr = clip.get_frame(sample_t)
        img = Image.fromarray(arr).convert("RGB")
        # Crop out bottom/corner watermarks (~10% bottom, ~4% top, ~7% sides) before scaling to 1080x1920
        crop_left = int(img.width * 0.07)
        crop_right = int(img.width * 0.93)
        crop_top = int(img.height * 0.04)
        crop_bottom = int(img.height * 0.90)
        img = img.crop((crop_left, crop_top, crop_right, crop_bottom))
        if img.size != (WIDTH, HEIGHT):
            scale = max(WIDTH / img.width, HEIGHT / img.height)
            nw, nh = int(round(img.width * scale)), int(round(img.height * scale))
            img = img.resize((nw, nh), Image.Resampling.BILINEAR)
            left = (nw - WIDTH) // 2
            top = (nh - HEIGHT) // 2
            img = img.crop((left, top, left + WIDTH, top + HEIGHT))
        return img

    bg_curr = bg_images[scene_idx % len(bg_images)]
    return apply_ken_burns(bg_curr, scene_idx, s_prog, t=t)


def render_fact_frame(
    t: float,
    total_duration: float,
    scene_timings: List[Dict[str, Any]],
    caption_segments: List[Dict[str, Any]],
    bg_images: List[Image.Image],
    vignette_mask: Image.Image,
    font_badge: ImageFont.FreeTypeFont,
    font_main: ImageFont.FreeTypeFont,
    font_small: ImageFont.FreeTypeFont,
    bg_videos: Optional[List[Optional[VideoFileClip]]] = None,
) -> np.ndarray:
    # 1. Determine active scene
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

    scene_color = hex_to_rgb(active_scene.get("highlight_color", "#CCFF00"), COLOR_LIME)

    # 2. Select background video/image with 0.35s smooth crossfade
    s_dur = max(0.1, active_scene["end"] - active_scene["start"])
    s_elapsed = max(0.0, t - active_scene["start"])
    s_prog = min(1.0, s_elapsed / s_dur)

    frame_pil = get_scene_frame(active_idx, s_elapsed, s_prog, t, bg_images, bg_videos)

    trans_dur = 0.35
    if active_idx > 0 and s_elapsed < trans_dur:
        prev_idx = active_idx - 1
        prev_dur = max(0.1, scene_timings[prev_idx]["end"] - scene_timings[prev_idx]["start"])
        prev_frame = get_scene_frame(prev_idx, prev_dur, 1.0, t, bg_images, bg_videos)
        alpha = ease_out_cubic(s_elapsed / trans_dur)
        frame_pil = Image.blend(prev_frame, frame_pil, alpha=alpha)

    # Keep 3D Pixar artwork bright and vibrant (subtle vignette only at outer edges)
    vignette_layer = Image.new("RGB", (WIDTH, HEIGHT), (0, 0, 0))
    vignette_soft = vignette_mask.point(lambda p: int(p * 0.45))
    frame_pil.paste(vignette_layer, (0, 0), vignette_soft)

    draw = ImageDraw.Draw(frame_pil, "RGBA")

    # 3. Subtle luminous floating micro-particles
    for p_i in range(14):
        seed_x = ((p_i * 197 + 53) % 960) + 60
        speed = 55 + (p_i % 5) * 18
        px = int(seed_x + 24 * math.sin(t * 1.4 + p_i * 0.9))
        py = int((HEIGHT - ((t * speed + p_i * 115) % HEIGHT)))
        radius = 2 + (p_i % 3)
        p_col = scene_color if p_i % 2 == 0 else COLOR_CYAN
        alpha_p = int(75 + 55 * math.sin(t * 2.5 + p_i))
        draw.ellipse(
            [(px - radius, py - radius), (px + radius, py + radius)],
            fill=(p_col[0], p_col[1], p_col[2], max(20, min(140, alpha_p))),
        )

    # 4. Top Brand Watermark & Animated Scene Phase Badge (compact, unobtrusive)
    brand_title = "DOPAMINE & DIGITAL"
    bt_box = draw.textbbox((0, 0), brand_title, font=font_small)
    bt_w = bt_box[2] - bt_box[0]
    draw.text(((WIDTH - bt_w) // 2 + 2, 112), brand_title, font=font_small, fill=(0, 0, 0, 180))
    draw.text(((WIDTH - bt_w) // 2, 110), brand_title, font=font_small, fill=(235, 240, 250, 220))

    badge_text = active_scene.get("phase", "PSYCHOLOGY FACT").upper()
    b_box = draw.textbbox((0, 0), badge_text, font=font_badge)
    b_w = (b_box[2] - b_box[0]) + 52
    b_h = 54
    b_x1 = (WIDTH - b_w) // 2
    slide_offset = int((1.0 - ease_out_cubic(min(1.0, s_elapsed / 0.25))) * -24)
    b_y1 = 158 + slide_offset

    draw.rounded_rectangle(
        [(b_x1, b_y1), (b_x1 + b_w, b_y1 + b_h)],
        radius=16,
        fill=(12, 14, 20, 195),
        outline=scene_color,
        width=3,
    )
    draw.text((b_x1 + 26, b_y1 + 11), badge_text, font=font_badge, fill=scene_color)

    # 5. Clean Reel-Style Animated Captions (lower-center, crisp outline, no heavy box)
    active_cap = None
    for seg in caption_segments:
        if seg["start"] <= t <= seg["end"]:
            active_cap = seg
            break

    if active_cap:
        text_str = active_cap["text"].strip()
        words = text_str.split()

        p_dur = max(0.1, active_cap["end"] - active_cap["start"])
        p_time = min(p_dur, max(0.0, t - active_cap["start"]))
        active_w_idx = min(len(words) - 1, int((p_time / p_dur) * len(words)))

        # Pop-in vertical bounce over first 0.14s of phrase
        pop_offset = int((1.0 - ease_out_cubic(min(1.0, p_time / 0.14))) * 16)

        lines = textwrap.wrap(text_str, width=20)
        line_height = 88
        total_text_h = len(lines) * line_height
        y_cursor = 1280 - (total_text_h // 2) + pop_offset

        w_counter = 0
        for line in lines:
            line_words = line.split()
            line_w = 0
            word_spacings = []
            for w in line_words:
                wb = draw.textbbox((0, 0), w, font=font_main)
                ww = wb[2] - wb[0]
                word_spacings.append(ww)
                line_w += ww + 20
            line_w -= 20

            x_cursor = (WIDTH - line_w) // 2
            for idx_w, w in enumerate(line_words):
                is_active = (w_counter == active_w_idx)
                ww = word_spacings[idx_w]

                if is_active:
                    draw.rounded_rectangle(
                        [(x_cursor - 12, y_cursor - 4), (x_cursor + ww + 12, y_cursor + 74)],
                        radius=14,
                        fill=(scene_color[0], scene_color[1], scene_color[2], 240),
                    )
                    draw.text((x_cursor, y_cursor), w, font=font_main, fill=(10, 12, 16))
                else:
                    # Crisp 3px dark outline + drop shadow for high legibility over bright 3D scenes
                    for ox, oy in [(-3, -3), (3, -3), (-3, 3), (3, 3), (0, 5)]:
                        draw.text((x_cursor + ox, y_cursor + oy), w, font=font_main, fill=(0, 0, 0, 235))
                    draw.text((x_cursor, y_cursor), w, font=font_main, fill=COLOR_WHITE)

                x_cursor += ww + 20
                w_counter += 1

            y_cursor += line_height

    # 6. Sleek Bottom Progress Line
    prog_ratio = min(1.0, max(0.0, t / max(0.1, total_duration)))
    draw.rounded_rectangle([(80, HEIGHT - 150), (WIDTH - 80, HEIGHT - 142)], radius=4, fill=(255, 255, 255, 65))
    fill_x = int(80 + (WIDTH - 160) * prog_ratio)
    draw.rounded_rectangle([(80, HEIGHT - 150), (fill_x, HEIGHT - 142)], radius=4, fill=scene_color)
    draw.ellipse([(fill_x - 7, HEIGHT - 153), (fill_x + 7, HEIGHT - 139)], fill=COLOR_WHITE)

    return np.array(frame_pil.convert("RGB"))


def assemble_video(mode: str, script_path: Path, outdir: Path) -> Path:
    outdir.mkdir(parents=True, exist_ok=True)
    with open(script_path, "r", encoding="utf-8") as f:
        script_data = json.load(f)

    captions_path = outdir / "captions.json"
    voiceover_path = outdir / "voiceover.mp3"
    if not captions_path.exists() or not voiceover_path.exists():
        raise FileNotFoundError("Missing voiceover.mp3 or captions.json. Run tts_generator.py first.")

    with open(captions_path, "r", encoding="utf-8") as f:
        captions_data = json.load(f)

    scene_timings = captions_data["scene_timings"]
    caption_segments = captions_data["caption_segments"]

    # Load animated .mp4 clips from <outdir>/scene_videos/ if present (matched by index/prefix)
    bg_videos: List[Optional[VideoFileClip]] = [None] * len(scene_timings)
    scene_vid_dir = outdir / "scene_videos"
    if scene_vid_dir.exists():
        vid_files = sorted(
            [p for p in scene_vid_dir.iterdir() if p.is_file() and p.suffix.lower() in (".mp4", ".mov", ".webm")]
        )
        for idx, s in enumerate(scene_timings):
            prefix = f"{idx + 1:02d}_"
            match = next((p for p in vid_files if p.name.startswith(prefix) or s.get("scene_id", "") in p.name), None)
            if not match and idx < len(vid_files):
                match = vid_files[idx]
            if match:
                bg_videos[idx] = VideoFileClip(str(match), audio=False)

    # Prefer 3D Pixar-style images in <outdir>/scene_images_3d/, then <outdir>/scene_images/
    bg_images: List[Image.Image] = []
    for folder_name in ("scene_images_3d", "scene_images"):
        scene_img_dir = outdir / folder_name
        if scene_img_dir.exists():
            scene_files = sorted(
                [p for p in scene_img_dir.iterdir() if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg")]
            )
            if scene_files:
                for p in scene_files:
                    bg_images.append(Image.open(str(p)).convert("RGB").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS))
                break

    # Fallback to assets/scene_bg_*.jpg if no custom scene images exist
    assets_dir = Path("assets")
    if not bg_images:
        bg_candidates = [
            assets_dir / "scene_bg_01.jpg",
            assets_dir / "scene_bg_02.jpg",
            assets_dir / "scene_bg_03.jpg",
        ]
        for bg_path in bg_candidates:
            if bg_path.exists():
                bg_images.append(Image.open(str(bg_path)).convert("RGB").resize((WIDTH, HEIGHT)))
    if not bg_images:
        bg_images.append(Image.new("RGB", (WIDTH, HEIGHT), COLOR_BG))

    vignette = get_vignette_mask(WIDTH, HEIGHT)

    font_badge = load_font(28, bold=True)
    font_main = load_font(66, bold=True)
    font_small = load_font(24, bold=True)

    voice_clip = AudioFileClip(str(voiceover_path))
    total_duration = float(voice_clip.duration)

    # Mix background ambient music at -18dB relative level
    bg_music_path = assets_dir / "dark_ambient_bg.wav"
    if bg_music_path.exists():
        bg_music = AudioFileClip(str(bg_music_path))
        if hasattr(bg_music, "subclipped"):
            bg_music = bg_music.subclipped(0, min(total_duration, bg_music.duration))
            if hasattr(bg_music, "with_volume_scaled"):
                bg_music = bg_music.with_volume_scaled(0.18)
                voice_clip = voice_clip.with_volume_scaled(1.15)
            elif hasattr(bg_music, "volumex"):
                bg_music = bg_music.volumex(0.18)
                voice_clip = voice_clip.volumex(1.15)
        else:
            if hasattr(bg_music, "loop") and bg_music.duration < total_duration:
                bg_music = bg_music.loop(duration=total_duration)
            else:
                bg_music = bg_music.subclip(0, min(total_duration, bg_music.duration))
            bg_music = bg_music.volumex(0.18)
            voice_clip = voice_clip.volumex(1.15)

        final_audio = CompositeAudioClip([bg_music, voice_clip])
    else:
        final_audio = voice_clip

    def make_frame(t: float) -> np.ndarray:
        return render_fact_frame(
            t=t,
            total_duration=total_duration,
            scene_timings=scene_timings,
            caption_segments=caption_segments,
            bg_images=bg_images,
            vignette_mask=vignette,
            font_badge=font_badge,
            font_main=font_main,
            font_small=font_small,
            bg_videos=bg_videos,
        )

    video_clip = VideoClip(make_frame, duration=total_duration)
    try:
        video_clip = video_clip.set_audio(final_audio)
    except AttributeError:
        video_clip = video_clip.with_audio(final_audio)

    final_video_path = outdir / "final_video.mp4"
    video_clip.write_videofile(
        str(final_video_path),
        fps=30,
        codec="libx264",
        audio_codec="aac",
        preset="faster",
        threads=4,
        logger=None,
    )

    video_clip.close()
    voice_clip.close()
    for vc in bg_videos:
        if vc is not None:
            vc.close()
    if bg_music_path.exists():
        bg_music.close()

    print(f"[OK] Cinematic Psychology Short assembled ({len(bg_images)} scene visuals): {final_video_path}")
    return final_video_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Assemble dark cinematic psychology video.")
    parser.add_argument("--mode", default="short")
    parser.add_argument("--script", default=None)
    parser.add_argument("--outdir", default=None)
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

    assemble_video(args.mode, script_path, outdir_path)


if __name__ == "__main__":
    main()
