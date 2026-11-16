---
name: 1_channel_setup
description: Complete branding, SEO channel description, 20 niche keywords, visual assets generation, and YouTube Studio verification checklist.
---

# Skill 1: Channel Setup & Brand Initialization (`1_channel_setup.md`)

## Purpose
Use this skill before publishing your first video (or when rebranding/auditing your channel) to configure a high-converting, policy-compliant YouTube channel in the **"Tech & AI Life Hacks for Everyday Productivity"** hybrid niche.

## Prerequisites
- Read `.agent/rules.md` to ensure all visual, editorial, and YPP compliance rules are loaded.
- Reference `docs/brand_kit.md` for the 8 vetted channel name candidates, ready-to-paste SEO description, and 20 channel-level keywords.

---

## Step-by-Step Execution Workflow

### Step 1: Select Channel Identity & Handle
1. Review the 8 channel name options in `docs/brand_kit.md`:
   - **Cognitive Stack** (`@CognitiveStackAI`)
   - **Brainware Hacks** (`@BrainwareHacks`)
   - **Neural Workflow** (`@NeuralWorkflow`)
   - **Zero Friction Lab** (`@ZeroFrictionLab`)
   - **The Mindful Automator** (`@MindfulAutomator`)
   - **Synapse & Systems** (`@SynapseAndSystems`)
   - **Ctrl+Alt+Focus** (`@CtrlAltFocus`)
   - **Dopamine & Digital** (`@DopamineAndDigital`)
2. Verify handle availability on YouTube (`https://www.youtube.com/@handle`).
3. Confirm the chosen name is updated in `data/inputs.json` under `channel_profile`.

### Step 2: Configure YouTube Studio Branding & SEO Metadata
1. Open **YouTube Studio -> Customization -> Profile**:
   - **Banner Image (2560x1440, safe area 1546x423):** Use `#121212` obsidian dark background, `#00F5D4` electric cyan accent line, and bold text: *"BRAIN SCIENCE + FREE AI TOOLS // WORK 10X CLEARER IN 60 SECONDS"*.
   - **Avatar (800x800):** Minimal geometric brain/lightning glyph in `#00F5D4` and `#CCFF00` on `#121212` background (high contrast at 36x36px mobile size).
   - **Video Watermark (150x150):** Clean "SUBSCRIBE" or minimalist cyan icon set to display across **"Entire Video"**.
2. Open **YouTube Studio -> Customization -> Basic Info**:
   - Copy and paste the **High-Converting SEO Channel Description** from `docs/brand_kit.md`.
   - Set **Links** on Banner:
     1. *Free AI & Brain-Hack Toolkit* (Link to your free Notion/Gumroad resource hub)
     2. *Weekly Workflow Newsletter / Community*
3. Open **YouTube Studio -> Settings -> Channel -> Basic Info**:
   - Set **Country of Residence**.
   - Paste all **20 Channel Keywords** from `docs/brand_kit.md`:
     `ai productivity hacks, tech life hacks, free ai tools, productivity psychology, zeigarnik effect productivity, second brain workflow, automate daily tasks, chatgpt productivity prompts, browser extensions for productivity, stop procrastination science, work smarter not harder, time management hacks, digital minimalism tools, cognitive load hacks, decision fatigue solutions, notion ai workflows, everyday ai tutorial, student productivity tools, focus hacks, no cost ai tools`

### Step 3: Unlock Intermediate & Advanced YouTube Features (Critical Day-1 Step)
YouTube restricts clickable external links in Shorts/descriptions, custom thumbnails, and pinned comments until verification is complete:
1. Go to **YouTube Studio -> Settings -> Channel -> Feature Eligibility**.
2. ** Tier 1 (Standard Features):** Enabled by default.
3. ** Tier 2 (Intermediate Features - Custom Thumbnails & Videos > 15 mins):** Complete immediate **Phone Number Verification** via SMS/Voice.
4. ** Tier 3 (Advanced Features - Clickable Links, Pinned Comments, Daily Upload Scaling, YPP Eligibility):** Complete immediately via a 30-second video verification, valid ID, or channel history building. *Do not skip Tier 3—without it, your affiliate links and Related Video funnels will have lower conversion.*

### Step 4: Configure Upload Defaults for Speed & Compliance
1. Go to **YouTube Studio -> Settings -> Upload Defaults**:
   - **Visibility:** Unlisted (so you can verify 4K/1080p HD processing, link Related Videos on Shorts, and post the pinned comment before flipping to Public).
   - **Category:** `Science & Technology` (or `Education`—keep consistent across all uploads so YouTube's topic classifier locks onto your audience faster).
   - **Video Language & Caption Certification:** `English (United States)` — Select *"This content has never aired on television in the U.S."*
   - **Comments:** *"Hold potentially inappropriate comments for review"*.
   - **Default Description Footer:** Paste the standard affiliate disclosure and toolkit footer from `docs/brand_kit.md`.

### Step 5: Verify Production Pipeline Readiness
Run the automated verification check in the workspace terminal to confirm Python dependencies, TTS synthesis, Thumbnail rendering, and Video assembly are operational:
```powershell
python scripts/thumbnail_generator.py --test
```
Once all checks pass, proceed to `.agent/skills/2_produce_short.md` to produce and publish your first Short.
