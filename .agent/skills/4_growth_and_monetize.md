---
name: 4_growth_and_monetize
description: 60-day growth coach, weekly YouTube Analytics feedback loop (CTR, APV, Swipe-Away Rate), automated script/hook tuning, and pre-YPP monetization tracker.
---

# Skill 4: 60-Day Growth Coach & Monetization Engine (`4_growth_and_monetize.md`)

## Purpose
Executes the weekly diagnostic and optimization loop across **Days 1–60**. This skill reads performance data from `data/analytics_log.json`, compares your channel's weekly metrics against realistic niche benchmarks, diagnoses exact bottlenecks (Hook Swipe-Away, Mid-Video Drop-off, Low Thumbnail CTR, or Low Pinned-Comment Conversion), and automatically updates `data/inputs.json` and future script rules.

---

## 1. Realistic Weekly KPI Benchmarks (`analytics_log.json`)

| Metric | Format | Danger Zone (Fix Immediately) | Healthy Baseline (Days 1–30) | Growth Target (Days 31–60) |
| :--- | :--- | :--- | :--- | :--- |
| **Viewed vs. Swiped Away** | Shorts | `< 62%` Viewed | `65% – 72%` Viewed | `> 75%` Viewed |
| **Average Percentage Viewed (APV)** | Shorts (45–60s) | `< 70%` | `78% – 88%` | `90% – 105%+` (Looping) |
| **Impressions Click-Through Rate (CTR)** | Long-Form | `< 4.0%` | `5.0% – 6.8%` | `7.5% – 10.5%` |
| **Average View Duration (AVD / APV)** | Long-Form (8m) | `< 32%` (`< 2:30`) | `38% – 45%` (`3:05 – 3:40`) | `> 48%` (`> 3:50`) |
| **Related Video Click-Through** | Shorts -> Long | `< 0.5%` | `1.2% – 2.0%` | `> 2.5%` |
| **Pinned Comment Link CTR** | Both | `< 0.8%` | `1.5% – 2.5%` | `> 3.0%` |

---

## 2. Automated Diagnostic & Adjustment Decision Tree

When running this skill at the end of each week, evaluate the latest entry in `data/analytics_log.json` and apply these binding adjustments to next week's scripts in `data/inputs.json`:

### Case A: Shorts "Viewed vs. Swiped Away" is `< 65%`
- **Root Cause:** The first 3 seconds (`0-3s`) are too slow, too abstract, or look like a generic slideshow.
- **Automated Action:**
  1. Shorten the opening hook sentence in `2_produce_short.md` to **under 12 words**.
  2. Replace passive hooks (*"Did you know your brain has a memory limit?"*) with direct second-person accusation hooks (*"Stop leaving 30 browser tabs open—it's dropping your IQ by 10 points."*).
  3. Force `highlight_color: "#FF3366"` (Coral Crimson alert badge) on Scene 1 (`hook`).

### Case B: Shorts "Viewed" is `> 70%`, but APV is `< 75%` (Drop-off between 15s and 35s)
- **Root Cause:** The psychological explanation (`4-12s`) is dragging on too long before showing the tool, OR the 3 tool steps feel repetitive.
- **Automated Action:**
  1. Cap Scene 2 (`psych_bias`) at strictly **8 seconds (22 words max)**.
  2. Increase TTS speaking rate from `+8%` to `+11%` in `script.json`.
  3. Cut total Short word count from `145 words` down to `125 words` (~44 seconds total runtime).

### Case C: Long-Form Impressions CTR is `< 4.5%` within First 24 Hours
- **Root Cause:** Thumbnail text is too cluttered OR title lacks a specific curiosity gap.
- **Automated Action:**
  1. Run `scripts/thumbnail_generator.py` with Variant B text (maximum 3 words, e.g., `"DELETE TO-DO LISTS"` with `#CCFF00` Acid Lime accent).
  2. Swap the live video title on YouTube to **Title Variant B** from `metadata.txt`.

### Case D: Long-Form Retention Drops Steeply in the First 30 Seconds (`< 55%` still watching at `0:30`)
- **Root Cause:** Hook failed to confirm the thumbnail promise immediately, or included unnecessary channel intro fluff.
- **Automated Action:**
  1. First sentence of `longform_script.json` MUST directly echo the exact words on the thumbnail within 4 seconds.
  2. Display the finished outcome screenshot at `0:08` before explaining the psychology.

---

## 3. Weekly Monetization & Funnel Audit Workflow

Every Sunday during your 60-day sprint, execute these 4 steps:

1. **Update `data/analytics_log.json`:** Input your weekly Views, Watch Hours, Net Subscribers, Shorts Viewed %, Long-Form CTR %, and Affiliate/Lead-Magnet clicks.
2. **Double-Down Winner Rule:** Identify the highest-retention video of the week. Generate **2 follow-up concepts** in `data/inputs.json`:
   - If a **Short** outperformed (`>75%` Viewed, `>90%` APV): Queue a **6–10 minute Long-Form deep dive** expanding that exact psychological principle + tool ecosystem, and link them via "Related Video".
   - If a **Long-Form** video outperformed (`>6.5%` CTR, `>42%` APV): Slice its 3 best tool steps into **3 standalone Shorts** pointing back to the parent Long-Form video.
3. **Pinned Comment Conversion Check:** Verify every published video has a live Pinned Comment containing:
   - A 1-sentence value hook (*"Want the exact copy-paste prompts from this video?"*)
   - Direct link to the Free Notion "Brain-Hack" Starter Kit (Gumroad/Payhip email capture) + 1 relevant SaaS affiliate tool (with FTC disclosure).
4. **YPP Threshold Tracker:** Calculate cumulative progress toward:
   - **YPP Tier 1 (Fan Funding / Supers / Memberships):** `500 Subscribers` + (`3,000 Watch Hours` OR `3,000,000 Shorts Views`).
   - **YPP Tier 2 (Full AdSense Revenue Share):** `1,000 Subscribers` + (`4,000 Watch Hours` OR `10,000,000 Shorts Views`).
