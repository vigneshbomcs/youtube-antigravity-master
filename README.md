# YouTube Antigravity Master — Autonomous Faceless YouTube Production & Monetization System

**Niche:** *"Tech & AI Life Hacks for Everyday Productivity"* (Psychological Productivity Principles + 100% Free AI/Tech Tool Tutorials)

Welcome to your zero-budget, end-to-end automated YouTube production, growth, and monetization workspace. Every rule, script, and skill in this repository is engineered to pass YouTube Partner Program (YPP) human review by enforcing original psychological commentary, dynamic visual transformations, and real step-by-step tool walkthroughs.

---

## 1. Complete Workspace Architecture

```text
youtube-antigravity-master/
├── .agent/
│   ├── rules.md                      # Branding, SEO, CTR, & YouTube Originality Guardrails
│   └── skills/
│       ├── 1_channel_setup.md        # Branding, SEO description, keywords, & setup checklist
│       ├── 2_produce_short.md        # End-to-end 45-60s YouTube Short automation
│       ├── 3_produce_longform.md     # End-to-end 6-10 min Long-Form video & script automation
│       └── 4_growth_and_monetize.md  # 60-day growth coach, analytics loop, & monetization tracker
├── docs/
│   ├── brand_kit.md                  # 8 channel names, SEO bio, visual/audio identity, setup checklist
│   ├── 60_day_growth_plan.md         # Daily posting cadence, thumbnail/title rules, retention & KPIs
│   └── 60_day_monetization_plan.md   # Realistic YPP roadmap, weekly affiliate/product actions, compliance
├── scripts/
│   ├── tts_generator.py              # Free edge-tts voiceover + word/sentence timestamp generator
│   ├── thumbnail_generator.py        # High-CTR dark-mode thumbnail generator (1280x720) via Pillow
│   └── video_assembler.py            # MoviePy/FFmpeg video builder (Shorts 9:16 & Long-Form 16:9)
├── data/
│   ├── inputs.json                   # Custom topics, tools, and affiliate links queue
│   └── analytics_log.json            # Weekly CTR, retention, and reach tracker for AI adjustments
├── output/                           # Auto-generated folders per video (YYYY-MM-DD_slug)
├── requirements.txt                  # edge-tts, moviepy, pillow, numpy, imageio-ffmpeg
└── README.md                         # Complete guide to running the 4 Antigravity skills
```

---

## 2. Quick-Start Environment Setup

All production tools are 100% free and run locally in Python:

```powershell
# 1. Navigate to the workspace directory
cd "C:\Users\VIGNESH B\.gemini\antigravity\scratch\youtube-antigravity-master"

# 2. Activate the virtual environment (or install dependencies via pip/uv)
.\.venv\Scripts\activate
pip install -r requirements.txt
```

---

## 3. How to Run the 4 Antigravity Skills

### Skill 1: Channel Setup & Brand Initialization (`.agent/skills/1_channel_setup.md`)
**When to run:** Day 1 before uploading your first video.
- **What it does:** Walks you through selecting your channel name from `docs/brand_kit.md`, pasting the high-converting SEO description and 20 channel keywords into YouTube Studio, unlocking Tier 2 & Tier 3 Feature Eligibility (for custom thumbnails and clickable Pinned Comment links), and verifying the local Python rendering pipeline.
- **Prompt to trigger in Antigravity:**
  > *"Run Skill `1_channel_setup.md` and verify my brand configuration and pipeline readiness."*

### Skill 2: Produce a 45–60s YouTube Short (`.agent/skills/2_produce_short.md`)
**When to run:** 5x/week during Days 1–30; 4x/week during Days 31–60.
- **What it does:** Pulls the next Short from `data/inputs.json`, generates a 130–150 word script (`script.json`) structured around `[0-3s] Hook -> [4-12s] Psychological Bias -> [13-45s] 3-Step Free Tool Demo -> [46-60s] Payoff + CTA`, synthesizes neural voiceover and exact word/phrase timestamps (`voiceover.mp3`, `captions.json`), generates a `1280x720` thumbnail (`thumbnail.png`), and renders a `1080x1920` vertical video (`final_video.mp4`) plus `metadata.txt`.
- **CLI Commands:**
  ```powershell
  python scripts/tts_generator.py --script "output/2026-11-12_zeigarnik_tab_overload/script.json" --outdir "output/2026-11-12_zeigarnik_tab_overload"
  python scripts/thumbnail_generator.py --script "output/2026-11-12_zeigarnik_tab_overload/script.json" --output "output/2026-11-12_zeigarnik_tab_overload/thumbnail.png"
  python scripts/video_assembler.py --mode short --script "output/2026-11-12_zeigarnik_tab_overload/script.json" --outdir "output/2026-11-12_zeigarnik_tab_overload"
  ```

### Skill 3: Produce a 6–10 Minute Long-Form Video (`.agent/skills/3_produce_longform.md`)
**When to run:** Weekly every Wednesday starting Day 31 (or earlier once you spot a breakout Short).
- **What it does:** Generates a 900–1,300 word structured script (`longform_script.json`) with 90-second open loops and a human-readable production storyboard (`storyboard.md`), synthesizes full-length narration, builds a `1280x720` high-CTR thumbnail, and exports a `1920x1080` widescreen `final_video.mp4` with chapter timestamps in `metadata.txt`.
- **CLI Commands:**
  ```powershell
  python scripts/tts_generator.py --script "output/<folder>/longform_script.json" --outdir "output/<folder>"
  python scripts/thumbnail_generator.py --script "output/<folder>/longform_script.json" --output "output/<folder>/thumbnail.png"
  python scripts/video_assembler.py --mode long --script "output/<folder>/longform_script.json" --outdir "output/<folder>"
  ```

### Skill 4: Weekly Growth & Monetization Coach (`.agent/skills/4_growth_and_monetize.md`)
**When to run:** Every Sunday evening.
- **What it does:** Audits your weekly metrics in `data/analytics_log.json` (Shorts Viewed vs. Swiped Away %, Average Percentage Viewed, Long-Form CTR %, and Pinned Comment clicks), diagnoses retention drop-offs, tunes hook length and TTS speed for next week's queue, and tracks your cumulative progress toward YPP Tier 1 (500 subs + 3,000 watch hours) and Tier 2 (1,000 subs + 4,000 watch hours) alongside Day-1 affiliate and Gumroad lead-magnet revenue.
