---
name: 3_produce_longform
description: End-to-end 6-10 minute Long-Form video & script automation (900-1,300 words, 90-second open loops, storyboard.md, longform_script.json, 1920x1080 video assembly, and high-CTR thumbnail).
---

# Skill 3: Produce High-Retention Long-Form Video (`3_produce_longform.md`)

## Purpose
Automates the production of a **6 to 10 minute (900–1,300 word)** horizontal (`1920x1080`) YouTube deep-dive video that bridges behavioral neuroscience/psychology with a complete, zero-cost AI productivity system. Long-form videos are the primary driver of the **3,000 / 4,000 Watch Hours** required for YouTube Partner Program (YPP) monetization and generate the highest conversion rates for affiliate links and digital lead magnets.

## Output Artifacts (Saved to `output/YYYY-MM-DD_<slug>/`)
- `longform_script.json` — Complete 900–1,300 word structured script with 90-second open loops, scene-by-scene narration, UI walkthrough specs, zoom cues, and sound effect markers
- `storyboard.md` — Human-readable production storyboard detailing visual directions, on-screen text overlays, B-roll/screen-recording cues, and editing transitions
- `voiceover.mp3` — Full-length neural voiceover via `edge-tts`
- `captions.json` — Synchronized sentence/phrase timestamps
- `thumbnail.png` — `1280x720` high-CTR dark-mode thumbnail
- `final_video.mp4` — `1920x1080` widescreen MP4 with chapter markers, dynamic zoom keyframes, animated step cards, and burned-in captions
- `metadata.txt` — 3 A/B test titles, SEO description with YouTube Chapter Timestamps (`00:00`), 20 tags, and Pinned Comment funnel

---

## The 6–10 Minute Long-Form Retention Architecture (900–1,300 Words)

Every long-form script MUST follow this 7-Chapter structure with **Open Loops planted every 90 seconds**:

| Chapter | Timeframe | Word Count | Retention Objective |
| :--- | :--- | :--- | :--- |
| **Ch 1: The 5-Second Hook & Stakes** | `0:00 - 0:45` | ~120 words | Call out a painful daily workflow failure within 5 seconds. Validate the viewer's frustration and plant **Open Loop #1** (the counter-intuitive 3-part system revealed in Ch 5). |
| **Ch 2: The Hidden Brain Bug (Psychology)** | `0:45 - 2:15` | ~220 words | Break down the cognitive science (e.g., *Decision Fatigue + Context-Switching Residue*). Show a visual diagram of why willpower fails. Plant **Open Loop #2** at `1:30`. |
| **Ch 3: Why Traditional Advice Fails** | `2:15 - 3:30` | ~180 words | Debunk rigid planners, paid subscriptions, or overly complex 20-page Notion templates. Introduce the **"Zero-Friction Rule."** |
| **Ch 4: Phase 1 — Capture & Triage (Free Tool #1)** | `3:30 - 5:00` | ~220 words | Live screen walkthrough of Step 1. Show exact inputs, keyboard shortcuts, and immediate relief. Plant **Open Loop #3** at `4:30` (the automation trigger in Phase 3). |
| **Ch 5: Phase 2 — AI Cognitive Offloading (Free Tool #2)** | `5:00 - 6:45` | ~250 words | Live screen walkthrough of Step 2. Provide the exact copy-paste system prompt on screen and explain *why* each constraint in the prompt prevents generic AI fluff. |
| **Ch 6: Phase 3 — The 60-Second Daily Reset Loop** | `6:45 - 8:00` | ~180 words | Close Open Loop #3. Show how to chain Phase 1 and Phase 2 into a 60-second morning or evening habit loop using a free browser bookmarklet or OS shortcut. |
| **Ch 7: The 24-Hour Challenge & Resource CTA** | `8:00 - 8:45` | ~110 words | Give the viewer a concrete 24-hour micro-challenge. Point to the free template/prompt pack in the Pinned Comment and link directly to the next binge-worthy video on screen. |

---

## Step-by-Step Execution Workflow

### Step 1: Select Long-Form Topic from `data/inputs.json`
1. Read `data/inputs.json` and pick the target item where `"format": "long"` (or convert a top-performing Short from `data/analytics_log.json` with >70% Viewed rate into a full 8-minute deep dive).
2. Create folder `output/YYYY-MM-DD_<slug>/`.

### Step 2: Generate `longform_script.json` and `storyboard.md`
1. Write `output/YYYY-MM-DD_<slug>/longform_script.json` with 12–18 granular scenes totaling **900 to 1,300 words**. Every scene object must include:
   - `id`, `chapter`, `time_range`, `phase`
   - `narration` (conversational, zero fluff, active voice)
   - `on_screen_text` (max 6 words per overlay)
   - `ui_title` & `ui_action` (for screen demo / visual synthesis)
   - `visual_direction` (camera zoom cue, highlight box coordinates, or diagram spec)
   - `editing_cue` (e.g., `ZOOM_IN_110`, `SFX_WHOOSH_SUBTLE`, `OPEN_LOOP_BADGE`)
   - `highlight_color` (`#00F5D4`, `#CCFF00`, or `#FF3366`)
2. Generate `output/YYYY-MM-DD_<slug>/storyboard.md` containing a complete production table mapping timestamps, narration, visual screen actions, text callouts, open-loop markers, and editing instructions.

### Step 3: Capture Screen Walkthroughs or Render Deterministic Widescreen UI Scenes
- Use the Antigravity Browser Agent to record live demonstrations (`raw_demo.mp4`), or let `scripts/video_assembler.py --mode long` render full `1920x1080` widescreen dark-mode application canvases with multi-panel workflow diagrams, code/prompt blocks, and animated progress indicators.

### Step 4: Synthesize Full Voiceover & Caption Timestamps
```powershell
python scripts/tts_generator.py --script "output/YYYY-MM-DD_<slug>/longform_script.json" --outdir "output/YYYY-MM-DD_<slug>"
```

### Step 5: Generate High-CTR Widescreen Thumbnail (`1280x720`)
```powershell
python scripts/thumbnail_generator.py --script "output/YYYY-MM-DD_<slug>/longform_script.json" --output "output/YYYY-MM-DD_<slug>/thumbnail.png"
```

### Step 6: Assemble `1920x1080` Widescreen Video & Export Chapter Metadata
```powershell
python scripts/video_assembler.py --mode long --script "output/YYYY-MM-DD_<slug>/longform_script.json" --outdir "output/YYYY-MM-DD_<slug>"
```

### Step 7: Link Related Shorts to This Long-Form Video (The Hybrid Funnel)
Once uploaded to YouTube Studio:
1. Open the 3–4 Shorts published earlier that week in YouTube Studio.
2. Set their **"Related Video"** field to point directly to this Long-Form upload.
3. This bridges high-velocity Shorts discovery feed traffic directly into 6–10 minute Long-Form Watch Time.
