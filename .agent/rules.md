# Antigravity Rules: Branding, SEO, CTR, & YouTube Originality Guardrails

This file defines the immutable operational, creative, and policy compliance guardrails for the **"Tech & AI Life Hacks for Everyday Productivity"** faceless YouTube channel automation system. Every agent, skill, and production script must enforce these rules before generating scripts, visuals, audio, or metadata.

---

## 1. Core Niche Positioning & Value Proposition
- **Channel Brand:** **Dopamine & Digital** (`@DopamineAndDigital`)
- **Core Niche:** **Human Hormones (Older Days vs. Today's Life) & Real-World Psychological Terms**.
- **Core Topics (2 Unified Pillars):**
  1. **Human Hormones: Older Days vs. Today's Life (Combined Pillar):** Always contrast how human hormones (Testosterone, Dopamine, Cortisol, Melatonin, Growth Hormone) worked in the older days—especially in older-era lifters and earlier generations—versus how modern habits (screens, late-night light, sitting, constant stress) disrupt them today, plus the simple fix.
  2. **Psychological Terms & Real-World Brain Behavior (Not Generic Facts):** Explain named human psychological terms and mechanisms (e.g., *Hedonic Treadmill, Loss Aversion, Zeigarnik Effect, Conditioning, Cognitive Dissonance*) in plain English—showing **how the brain actually behaves** and connecting it directly to **real-world, everyday live examples** (at the gym, scrolling at night, talking to people, or avoiding hard tasks).
- **Dual-Level Audience Rule ("Simple Enough for Beginners, Sharp Enough for Experts"):**
  - **For Zero-Knowledge Viewers:** Never assume prior science knowledge. Explain every hormone or psychological term in plain, everyday English using relatable analogies (e.g., *"Cortisol is your body's alarm bell"* or *"Dopamine is your brain's craving fuel"*).
  - **For Knowledgeable Viewers:** Keep the underlying mechanism 100% accurate, cite real physiological cause-and-effect, and always give a concrete, actionable fix rather than generic clichés.
- **No Hype / Zero Clickbait Dishonesty:** Never make fake medical claims or promise overnight miracles. Keep content educational, grounded, and high-retention.

---

## 2. YouTube Monetization & Original Content Compliance Guardrails (YPP Policy)
YouTube's Partner Program (YPP) human reviewers actively reject channels under **"Reused Content"** or **"Inauthentic / Mass-Produced Repetitive Content"** policies when videos look like templated slideshows or scraped compilations. Every video produced by this system MUST satisfy all five compliance pillars:

### Pillar 1: Original Psychological Commentary ("The Why Before The How")
- Never read software documentation or generic feature lists aloud.
- Every script must open by diagnosing *why* the viewer's brain struggles with a specific task (e.g., **Zeigarnik Effect**, **Decision Fatigue**, **Parkinson's Law**, **Context-Switching Residue**, **Ebbinghaus Forgetting Curve**, **Hick's Law**).
- Explain the cognitive mechanism in plain, conversational English before introducing the digital tool as the tactical mechanism to bypass that bias.

### Pillar 2: 100% Custom Live Screen Recordings (Zero Scraped Footage)
- **Strictly Prohibited:** Downloading or splicing promotional trailers, TikToks, other YouTubers' tutorials, or vendor marketing videos.
- **Required:** Every demonstration must be captured live in a clean browser/desktop workspace via the Antigravity Browser Agent (`raw_demo.mp4`) or generated via our deterministic step-by-step UI walkthrough engine in `scripts/video_assembler.py`.
- Always show real inputs (prompts, sample text, realistic workflows) and real outputs.

### Pillar 3: Transformational Visual Editing & Dynamic Motion
- Never leave a static frame on screen for more than **4.5 seconds**.
- Apply continuous smooth Ken Burns / dynamic zoom-in keyframes (`1.00x -> 1.12x`), dark-mode framing (`#121212`), step indicator badges, callout highlights (`#00F5D4` and `#CCFF00`), and burned-in synchronized captions.
- Every scene transition must correspond to a logical shift in the script (Hook -> Brain Bug -> Step 1 -> Step 2 -> Step 3 -> Payoff).

### Pillar 4: Anti-Repetitive Structure Across Videos
- Do not reuse identical opening sentences, identical background visual loops, or robotic filler phrases ("In today's video we will explore...", "Without further ado...", "Let's dive right in!").
- Vary the psychological angle, vocal pacing, and visual callout placement per video.

### Pillar 5: FTC & YouTube Affiliate Disclosure Compliance
- Whenever an affiliate link or own digital product is referenced in a description or pinned comment, include a clear disclosure (`*Disclosure: Some links below are affiliate links, meaning I may earn a small commission at zero extra cost to you.*`).
- Never gate the core tutorial answer behind a paid link—the video itself must deliver 100% standalone value.

---

## 3. Visual & Audio Identity System (Dark-Mode High-Contrast Spec)

| Element | Specification | Hex / Value | Usage Rule |
| :--- | :--- | :--- | :--- |
| **Primary Canvas** | Deep Obsidian Dark | `#121212` | All video canvases, terminal cards, and thumbnail backgrounds |
| **Elevated Surface** | Slate Carbon | `#1E1E24` | UI containers, step cards, caption backing boxes |
| **Primary Accent** | Electric Cyan | `#00F5D4` | Primary keyword highlight, active UI border, progress bars |
| **Secondary Callout** | Acid Lime | `#CCFF00` | Pattern-interrupt badges, numbers, CTA arrows, key warnings |
| **Alert / Pain Point** | Coral Crimson | `#FF3366` | Used only in Hook scenes or thumbnail "BEFORE / STOP" badges |
| **Primary Text** | Pure Crisp White | `#FFFFFF` | Main headings, active captions, body text (`>= 95%` contrast) |
| **Muted Text** | Cool Grey | `#A0AAB2` | Subtitles, timestamps, secondary labels |
| **Typography** | Bold Geometric Sans | `Montserrat Bold` / `Arial Bold` / `Segoe UI Bold` | Uppercase or Title Case for hooks & thumbnails; high legibility on mobile |
| **Voiceover Persona** | Fast, Authoritative, Crisp | `en-US-ChristopherNeural` or `en-US-AriaNeural` (`+8%` rate) | Zero dead air > 0.25s; conversational cadence |

---

## 4. High-CTR Title & Packaging Rules

### Title Rules (Long-Form & Shorts)
1. **Character Limit:** Keep primary title hook under **55 characters** (max 68 characters total) so it never truncates on mobile feeds.
2. **Formula:** `[Specific Daily Pain / Time Waste] + [Psychological Trigger or Free AI Mechanism] + (Concrete Outcome/Timeframe)`
3. **Always Generate 3 A/B Variants in `metadata.txt`:**
   - **Variant A (Curiosity + Contrarian):** *"Stop Using To-Do Lists (Use This Free AI Brain Dump Instead)"*
   - **Variant B (Direct Benefit + Time Saved):** *"How I Clear 4 Hours of Busywork in 60 Seconds (100% Free)"*
   - **Variant C (Psychological Mechanism Hook):** *"The 'Zeigarnik Loop' Trick + 1 Free Tool That Cures Procrastination"*

### Thumbnail Rules (1280x720 Long-Form)
1. **3-Element Rule:** Maximum 3 visual elements on canvas (1 High-Contrast Badge/Visual Diagram, 1 Bold 3–4 Word Text Hook, 1 Directional Callout/Outcome Metric).
2. **3-4 Word Text Cap:** Never repeat the video title verbatim on the thumbnail. Use 3 to 4 punchy words in giant bold typography (`#FFFFFF` + `#00F5D4` / `#CCFF00` accent).
3. **Mobile Squint Test:** Must remain 100% readable when scaled down to `168x94` pixels.

---

## 5. Retention & Script Pacing Rules
- **First 3 Seconds (Hook):** Zero channel intros, zero logos, zero "Hey guys." Start mid-thought calling out an immediate relatable frustration.
- **Visual Reset Every 4–6 Seconds:** Change zoom factor, step card, highlighted word, or on-screen text overlay every 4 to 6 seconds.
- **90-Second Open Loops (Long-Form):** Every 90 seconds in a 6–10 minute video, plant a forward-looking curiosity loop (*"In two minutes I'll show you the hidden keyboard shortcut that automates this entire prompt, but first look at why step two fails for 90% of people..."*).
- **Frictionless Payoff CTA:** End every Short by pointing either to the **Linked Related Long-Form Video** (for Watch Time compounding) or the **Pinned Comment** (for the free prompt sheet / tool checklist).
