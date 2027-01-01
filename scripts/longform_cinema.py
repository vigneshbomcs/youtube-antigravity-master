#!/usr/bin/env python3
"""
Standalone 100%-Cloud 16:9 Cinema Psychology Documentary Builder for Dopamine & Digital.
Completely isolated from the 3x/day Shorts autopilot (manual workflow_dispatch only).

Features:
- Edge-TTS deep cinematic narration (en-US-ChristopherNeural, zero quota limits)
- Real studio assets/dark_ambient_bg.wav gently mixed under narration
- Side-by-side Split-Screen Comparison (LEFT vs RIGHT) or Full-Frame muted Fair-Use movie cuts from Google Drive
- Zero Openverse / zero watermarked stock-photo fallbacks (direct Cloudflare FLUX or real movie stills)
- Automatic 14-language localized Titles & Descriptions + custom 1280x720 thumbnail + first comment
"""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
import re
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import edge_tts
import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-7s | %(message)s")
logger = logging.getLogger("longform_cinema")

TARGET_LOCALIZATION_LANGS: dict[str, str] = {
    "hi": "Hindi", "ta": "Tamil", "kn": "Kannada", "ml": "Malayalam", "te": "Telugu",
    "zh-CN": "Chinese (Simplified)", "ko": "Korean", "ja": "Japanese", "es": "Spanish",
    "pt-BR": "Portuguese (Brazil)", "id": "Indonesian", "fr": "French", "de": "German", "ar": "Arabic",
}

EPISODES: dict[str, dict[str, Any]] = {
    "ep8": {
        "slug": "how_dune_created_star_wars_1977_explained",
        "title": "How Dune (1965) Secretly Created Star Wars (1977) & Modern Sci-Fi",
        "split_screen_mode": True,
        "left_keywords": ("dune", "paul", "chani", "arrakis", "fremen", "atreides", "worm", "harkonnen", "sand", "desert"),
        "right_keywords": ("star", "wars", "luke", "vader", "jedi", "tatooine", "force", "han", "leia", "saber", "empire", "obi"),
        "thumbnail_badge": "DUNE PART 3 OF 5",
        "thumbnail_headline": ("DUNE", "CREATED", "STAR WARS?"),
        "pinned_comment": "Which Dune -> Star Wars parallel blew your mind the most — Arrakis vs. Tatooine, The Voice vs. Jedi Mind Trick, or the bloodline twist? Drop your pick below!",
        "tags": [
            "Dune and Star Wars", "How Dune Inspired Star Wars", "Dune 1965", "Star Wars 1977",
            "Jodorowsky Dune", "Arrakis vs Tatooine", "Paul Atreides vs Luke Skywalker",
            "Dune History Explained", "Sci-Fi Cinema History", "Dopamine and Digital",
        ],
        "sources": [
            ("Encyclopaedia Britannica — Frank Herbert & Dune (1965)", "https://www.britannica.com/topic/Dune-novel-by-Herbert"),
            ("Encyclopaedia Britannica — Star Wars (1977, George Lucas)", "https://www.britannica.com/topic/Star-Wars-film-series"),
            ("Encyclopaedia Britannica — Alejandro Jodorowsky", "https://www.britannica.com/biography/Alejandro-Jodorowsky"),
        ],
        "chapters": [
            {
                "chapter_no": 1, "skip_card": True,
                "label": "The 1977 Shock — Dune or Star Wars?",
                "card_kicker": "CHAPTER 01", "card_headline": "THE 1977 SHOCK", "card_sub": "Dune (1965) vs. Star Wars (1977)", "card_accent": (234, 179, 8),
                "narration": (
                    "Stop and listen to this plot summary for ten seconds. "
                    "A young hero grows up on a harsh desert planet ruled by a ruthless Galactic Empire. "
                    "Smugglers traffic a priceless substance called spice. Moisture farmers struggle to survive in the sand. "
                    "An ancient mystical order teaches him how to bend minds with his voice, and in the biggest twist of the story, "
                    "he discovers the terrifying villain of the Empire is actually his own bloodline. "
                    "Wait — did I just describe Star Wars from 1977, or Frank Herbert's novel Dune from 1965? "
                    "Welcome to Part Three of our five-part Dune deep-dive series. "
                    "Today, we are putting Dune and Star Wars side by side to uncover how a single 1965 desert novel quietly built the entire blueprint of modern science fiction."
                ),
                "ai_scenes": [
                    "ultra HD 8k epic sci-fi cinema still, vast golden desert dunes under glowing twin suns on the left merging into a starry galactic horizon on the right, 35mm anamorphic film aesthetic, no text, no logos, no faces",
                    "ultra HD 8k dramatic sci-fi still, lone cloaked desert traveler silhouette standing on an amber ridge watching distant monolith starships rise into twilight clouds, no text, no logos, no faces",
                    "ultra HD 8k retro 1977 cinema projection room still, warm glowing 35mm film beam cutting through dark theater dust toward a luminous golden desert screen, no text, no logos, no faces",
                ],
            },
            {
                "chapter_no": 2,
                "label": "Arrakis vs. Tatooine — The Desert Blueprint",
                "card_kicker": "CHAPTER 02 — THE DESERT", "card_headline": "ARRAKIS vs. TATOOINE", "card_sub": "Twin suns, moisture farms & giant sand beasts", "card_accent": (245, 158, 11),
                "narration": (
                    "Start with the most obvious visual parallel on screen: Arrakis and Tatooine. "
                    "In 1965, Frank Herbert spent years designing Arrakis as a living ecological puzzle — windtraps harvesting moisture from dry air, "
                    "fierce nomadic desert warriors hidden in the dunes, and colossal sandworms swallowing anything that stepped onto open sand. "
                    "Twelve years later, George Lucas opened Star Wars on Tatooine — complete with moisture vaporators pulling water from desert air, "
                    "hooded Sand People stalking the canyons, smugglers running spice through the Kessel Run, and eventually the giant tooth-lined Sarlacc pit buried in the dunes. "
                    "Even the iconic image of a young dreamer staring across golden desert sands toward an impossible destiny was born right here."
                ),
                "ai_scenes": [
                    "ultra HD 8k cinematic still, twin glowing orange suns setting over endless wind-rippled desert dunes and tall metallic moisture vaporator towers, warm amber haze, no text, no logos, no faces",
                    "ultra HD 8k epic sci-fi still, colossal circular sand vortex erupting in an endless orange desert under a blazing bronze sky, immense ancient scale, no text, no logos, no faces",
                    "ultra HD 8k moody desert still, narrow sunlit sandstone canyon walls casting deep crimson shadows across untouched sand, quiet frontier mystery, no text, no logos, no faces",
                ],
            },
            {
                "chapter_no": 3,
                "label": "The Bene Gesserit Voice vs. The Jedi Mind Trick",
                "card_kicker": "CHAPTER 03 — THE POWER", "card_headline": "VOICE vs. THE FORCE", "card_sub": "Mystical orders & mind control", "card_accent": (56, 189, 248),
                "narration": (
                    "Now compare the mystical powers at the heart of both universes. "
                    "In Dune, the ancient Bene Gesserit sisterhood trains for centuries to master The Voice — a hypnotic vocal pitch that bypasses conscious thought "
                    "and forces anyone who hears it to obey instantly. "
                    "In Star Wars, the ancient Jedi Order channels the Force to perform the Jedi Mind Trick — calmly speaking a command that rewires a weak mind in seconds. "
                    "Look even deeper: both Paul Atreides and Luke Skywalker are haunted by terrifying visions of the future that warn them about losing the people they love. "
                    "Even the early 1974 drafts of George Lucas's Star Wars script featured a princess smuggling precious aura-spice from a desert fortress!"
                ),
                "ai_scenes": [
                    "ultra HD 8k mystical sci-fi still, glowing pale cyan concentric sound ripples shimmering through golden dust inside a dark ancient stone temple, hypnotic power symbolism, no text, no logos, no faces",
                    "ultra HD 8k atmospheric sci-fi still, dim obsidian meditation hall illuminated by a single floating sapphire light orb above carved desert marble, quiet discipline mood, no text, no logos, no faces",
                    "ultra HD 8k poetic cinema still, luminous blue energy blade glow reflecting softly across dark wet stone pillars in midnight mist, iconic sci-fi mythos aesthetic, no text, no logos, no faces",
                ],
            },
            {
                "chapter_no": 4,
                "label": "The Bloodline Twist — Harkonnen vs. Darth Vader",
                "card_kicker": "CHAPTER 04 — THE TWIST", "card_headline": "THE BLOODLINE TWIST", "card_sub": "Baron Harkonnen vs. Darth Vader", "card_accent": (220, 38, 38),
                "narration": (
                    "Wait until you compare the biggest plot twist in both sagas. "
                    "In Dune, Paul Atreides grows up believing House Harkonnen is the ultimate evil responsible for destroying his family — "
                    "until his prescience reveals a shattering secret: Lady Jessica is Baron Harkonnen's secret daughter, making the Baron Paul's own grandfather. "
                    "In The Empire Strikes Back, Luke Skywalker battles the terrifying Darth Vader — only to hear the five most famous words in cinema history: "
                    "I am your father. "
                    "And both stories even feature twin siblings carrying hidden mystical power — Paul's sister Alia and later his twins Leto and Ghanima, mirroring Luke and Princess Leia."
                ),
                "ai_scenes": [
                    "ultra HD 8k dramatic dark cinema still, towering red-lit obsidian imperial bridge overlooking a starry void with two contrasting shadows facing each other, high tension reveal, no text, no logos, no faces",
                    "ultra HD 8k symbolic neo-noir still, fractured crimson and silver glass mirror reflecting two opposite light silhouettes in deep shadow, hidden bloodline theme, no text, no logos, no faces",
                    "ultra HD 8k moody sci-fi still, massive industrial catwalk suspended above a bottomless dark chasm lit by cold steel blue beams and red warning glow, classic sci-fi climax mood, no text, no logos, no faces",
                ],
            },
            {
                "chapter_no": 5,
                "label": "Jodorowsky's Legendary Unmade 1975 Dune Movie",
                "card_kicker": "CHAPTER 05 — 1975 SECRET", "card_headline": "THE UNMADE 1975 DUNE", "card_sub": "The giant concept book that reshaped Hollywood", "card_accent": (168, 85, 247),
                "narration": (
                    "Here is the wildest piece of hidden film history almost nobody knows. "
                    "Two years before Star Wars hit theaters, visionary director Alejandro Jodorowsky spent millions assembling a dream team to film Dune in 1975 — "
                    "recruiting legendary comic artist Moebius, surrealist painter H.R. Giger, visual effects pioneer Dan O'Bannon, and Pink Floyd for the soundtrack. "
                    "They printed a massive, telephone-book-sized storyboard bible containing every single shot of Dune and sent it to every major Hollywood studio. "
                    "The movie collapsed before filming — yet its artists went straight on to design Alien, Blade Runner, and influence the visual DNA of Star Wars, Terminator, and The Matrix. "
                    "The greatest sci-fi movie never made ended up shaping almost every blockbuster we grew up loving."
                ),
                "ai_scenes": [
                    "ultra HD 8k cinematic still, thick vintage leather-bound storyboard art book lying open on a dimly lit 1970s Hollywood drafting table surrounded by ink pens and glowing film slides, warm tungsten light, no text, no logos, no faces",
                    "ultra HD 8k surreal retro-futuristic sci-fi still, monumental biomechanoid stone archway towering inside a misty indigo cavern under ethereal golden beams, 1970s concept art atmosphere, no text, no logos, no faces",
                    "ultra HD 8k vintage film studio still, classic 1970s cinema camera on dolly tracks illuminated by smoky amber stage spotlights in an empty soundstage, nostalgic movie history mood, no text, no logos, no faces",
                ],
            },
            {
                "chapter_no": 6,
                "label": "Frank Herbert's 1977 Reaction & Part 4 Preview",
                "card_kicker": "CHAPTER 06 — LEGACY", "card_headline": "THE 1977 VERDICT", "card_sub": "Next: Every Dune movie ever made (1984-2026)", "card_accent": (234, 179, 8),
                "narration": (
                    "So what did Frank Herbert actually think when he sat in a movie theater and watched Star Wars in 1977? "
                    "Herbert spotted more than a dozen direct parallels right away — yet instead of filing a bitter lawsuit, he laughed with fellow sci-fi writers "
                    "and joked about founding the 'We're Too Big to Sue George Lucas Society.' "
                    "Because great mythology always evolves: Star Wars turned Dune's dark, cautionary tragedy into a hopeful space fairytale, "
                    "and nearly fifty years later, Denis Villeneuve finally brought Frank Herbert's darker, original vision to the big screen. "
                    "This was Part Three of our five-part Dune series. Next up in Part Four, we are breaking down every single Dune movie and miniseries ever made — from David Lynch's wild 1984 film to Villeneuve's trilogy. "
                    "Tell me in the comments: which Dune to Star Wars parallel surprised you the most? Subscribe to Dopamine and Digital so you don't miss Part Four!"
                ),
                "ai_scenes": [
                    "ultra HD 8k epic sci-fi still, calm twilight desert horizon beneath a sweeping Milky Way galaxy shimmering with warm amber and sapphire starlight, timeless sci-fi legacy mood, no text, no logos, no faces",
                    "ultra HD 8k classic empty movie theater aisle with a luminous golden projector beam cutting through floating dust toward a glowing widescreen horizon, documentary outro, no text, no logos, no faces",
                    "ultra HD 8k serene night sky over silent desert dunes reflecting twin distant moons, peaceful reflective ending frame, no text, no logos, no faces",
                ],
            },
        ],
    },
    "ep9": {
        "slug": "dark_netflix_explained_33_year_time_loop_psychology",
        "title": "DARK (Netflix) Explained: Why Your Brain Cannot Escape the 33-Year Time Loop",
        "split_screen_mode": False,
        "ai_video_clips_mode": True,
        "clip_filename_prefix": "2026-12-28",
        "thumbnail_badge": "CINEMA PSYCHOLOGY",
        "thumbnail_headline": ("DARK", "THE 33-YEAR", "MIND LOOP"),
        "hashtags": "#DARKNetflix #DARKExplained #CinemaPsychology #TimeLoop #DopamineAndDigital",
        "pinned_comment": "Which DARK twist broke your brain the most — the Bootstrap Paradox, Jonas becoming Adam, or the Origin World reveal? Drop your pick below!",
        "tags": [
            "DARK Netflix Explained", "DARK Ending Explained", "DARK Time Loop Explained",
            "Bootstrap Paradox DARK", "Jonas and Martha Explained", "Adam and Eva DARK",
            "Origin World DARK", "Cinema Psychology", "Movie Psychology Breakdown",
            "Dopamine and Digital", "Late Night Video Essay", "Sleep Video Essay",
        ],
        "sources": [
            ("Netflix — DARK (Created by Baran bo Odar & Jantje Friese, 2017-2020)", "https://www.netflix.com/title/80100172"),
            ("Arthur Schopenhauer — On the Freedom of the Will (1839)", "https://plato.stanford.edu/entries/schopenhauer/"),
            ("Bluma Zeigarnik — Memory of Unfinished Tasks (Zeigarnik Effect)", "https://www.britannica.com/science/Zeigarnik-effect"),
        ],
        "chapters": [
            {
                "chapter_no": 1, "skip_card": True,
                "label": "The Question Is Not Where — It Is When",
                "card_kicker": "CHAPTER 01", "card_headline": "NOT WHERE. WHEN.", "card_sub": "The 33-Year Winden Cycle", "card_accent": (234, 179, 8),
                "narration": (
                    "Most shows make you ask who did it. Netflix's DARK rewires your brain with a far more terrifying question: "
                    "not where someone disappeared, not how they vanished, but when. "
                    "Everything in the small rain-soaked town of Winden is chained to the number thirty-three. "
                    "Every thirty-three years, the lunar and solar calendars align in exact mathematical harmony, opening a wormhole inside the caves beneath the forest that links 1953, 1986, and 2019. "
                    "Once you understand the psychology hidden inside that thirty-three-year loop, you realize DARK is not really a show about time travel. "
                    "It is a mirror of why human beings keep repeating the exact pain they swear they will escape."
                ),
                "ai_scenes": [
                    "cinematic dark misty German pine forest at night in heavy rain, lone figure in bright yellow raincoat standing before a shadowed stone cave entrance, cold teal and emerald grading, 35mm film grain, no text",
                    "dark damp underground stone cave tunnel, rusted ancient iron door illuminated by warm flickering amber lantern light, swirling mist on wet stone, eerie cinema atmosphere, no text",
                ],
            },
            {
                "chapter_no": 2,
                "label": "The Nuclear Shadow & The Bootstrap Paradox",
                "card_kicker": "CHAPTER 02 — THE PARADOX", "card_headline": "EFFECT WITHOUT CAUSE", "card_sub": "The Bootstrap Paradox Explained", "card_accent": (56, 189, 248),
                "narration": (
                    "Looming behind every quiet breakfast table in Winden are two giant nuclear cooling towers pouring grey steam into a bruised sky. "
                    "Psychologically, the power plant represents the unspoken secret every family buries underground — the toxic truth everyone pretends not to see until it leaks out and poisons the next generation. "
                    "And inside that shadow lies the concept that breaks the human brain: the Bootstrap Paradox. "
                    "Imagine someone hands you a blueprint for a time machine, you build it, travel back in time, and hand that exact blueprint to your younger self. "
                    "Who actually invented it? Nobody. It is an effect with no original cause — and in DARK, even human beings become Bootstrap Paradoxes."
                ),
                "ai_scenes": [
                    "wide aerial cinematic shot over a dense dark misty pine forest toward two massive concrete nuclear cooling towers releasing slow white steam into a stormy grey sky, Nordic noir color palette, no text",
                    "macro cinematic shot of an intricate antique brass mechanical time machine with spinning golden gears and glowing blue energy rings in a dark candlelit wooden workshop, chiaroscuro lighting, no text",
                ],
            },
            {
                "chapter_no": 3,
                "label": "Schopenhauer & The Illusion of Free Will",
                "card_kicker": "CHAPTER 03 — FREE WILL", "card_headline": "YOU CANNOT WANT WHAT YOU WANT", "card_sub": "Jonas, The Stranger & Adam", "card_accent": (245, 158, 11),
                "narration": (
                    "The show opens with a chilling quote from philosopher Arthur Schopenhauer: a man can do what he wants, but he cannot want what he wants. "
                    "Every character in Winden believes they are fighting fate. Yet their very desperation to change the past is the exact gear that forces the past to happen. "
                    "Watch Jonas. He begins as the purest soul in Winden — a boy simply trying to save his father and the girl he loves. "
                    "Thirty-three years of grief turn him into the Stranger, convinced one more calculation will break the knot. "
                    "Sixty-six years of heartbreak turn him into Adam — a man so consumed by loss that he wants to erase time itself."
                ),
                "ai_scenes": [
                    "close-up cinematic shot of a vintage brass pocket watch on a rain-soaked dark wooden windowsill at night, cold blue moonlight and faint warm amber reflection, shallow depth of field, 35mm film, no text",
                    "moody cinematic shot of a solitary figure in a wet yellow raincoat walking along a fog-covered empty forest road at twilight, tall dark pine trees, melancholic teal and amber grading, no text",
                ],
            },
            {
                "chapter_no": 4,
                "label": "Adam vs. Eva & Generational Trauma",
                "card_kicker": "CHAPTER 04 — TWO WORLDS", "card_headline": "ADAM vs. EVA", "card_sub": "The Red Thread of Generational Trauma", "card_accent": (220, 38, 38),
                "narration": (
                    "Eventually the story splits reality in two. Adam's world wants to destroy the knot to end all suffering. "
                    "Eva's world wants to preserve the knot forever so her child survives. "
                    "That is not just sci-fi world-building — it is the ultimate psychological battle inside every grieving mind: the urge to erase what hurt us versus the terror of letting go. "
                    "And notice the single crimson thread tied through the caves and across the bunker walls. "
                    "In real psychology, we call that generational trauma. Unhealed wounds do not vanish when a decade ends — they travel forward through silence and fear, turning children into the exact parents they swore never to become."
                ),
                "ai_scenes": [
                    "surreal symmetrical wide shot of a misty forest road split into two mirrored reflections, left side cold midnight blue rain and right side eerie golden twilight fog, 70mm cinema look, no text",
                    "cinematic tracking shot following a single taut crimson red thread tied along dark wet underground cave rock walls illuminated by a flickering flashlight beam, psychological thriller mood, no text",
                ],
            },
            {
                "chapter_no": 5,
                "label": "Why Your Brain Obsesses Over DARK at 2 AM",
                "card_kicker": "CHAPTER 05 — THE OBSESSION", "card_headline": "WHY IT HAUNTS YOU", "card_sub": "The Zeigarnik Effect & The Origin World", "card_accent": (168, 85, 247),
                "narration": (
                    "Why do viewers finish DARK and still lie awake at two in the morning mapping timelines in their head? "
                    "Psychologists call it the Zeigarnik Effect combined with pattern hunger. Your brain is wired to close unfinished loops. "
                    "When a story proves that the beginning is the end and the end is the beginning, your mind keeps spinning long after the credits fade. "
                    "And then comes the final revelation: neither Adam's world nor Eva's world was ever meant to exist. "
                    "Both fractured universes were born from one single broken father — H.G. Tannhaus — who built a machine in 1986 because he could not bear losing his family on a rainy night."
                ),
                "ai_scenes": [
                    "dimly lit nocturnal study room at 2 AM, old wooden desk covered in vintage yellowed photographs and circular timeline maps, faint rain outside tall window, moody blue-green and warm lamp light, no text",
                    "glowing sphere of swirling golden and sapphire cosmic light hovering inside a dark concrete underground chamber, shimmering light fracturing into two parallel energy ripples, 70mm IMAX look, no text",
                ],
            },
            {
                "chapter_no": 6,
                "label": "The Only Way to Break the Knot",
                "card_kicker": "CHAPTER 06 — THE EXIT", "card_headline": "THE BEGINNING IS THE END", "card_sub": "Letting go breaks the loop", "card_accent": (234, 179, 8),
                "narration": (
                    "For three seasons, everyone tried to defeat the loop with more control, more violence, more time travel — and every attempt only tightened the knot. "
                    "The loop finally breaks only when Jonas and Martha do the one thing nobody else could: they let go of their own existence to save a family they will never meet, on a rain-slicked bridge in the Origin World. "
                    "As their worlds dissolve into golden dust, DARK leaves us with one unforgettable truth: what we know is a drop, what we do not know is an ocean. "
                    "The loops in our own lives never break when we fight the past harder. They break the moment we accept what happened, release the grip, and step out of the cave into a new timeline. "
                    "Which twist in DARK stayed with you the longest? Drop it in the comments, and subscribe to Dopamine and Digital for more late-night cinema psychology."
                ),
                "ai_scenes": [
                    "quiet stone bridge in a misty European town at night during gentle silver rain, warm streetlamps reflecting on wet cobblestones, glowing golden dust particles drifting upward into the night sky, no text",
                    "peaceful rising aerial shot above a misty German pine forest at dawn, first soft golden sunlight breaking through stormy clouds over wet treetops, serene cathartic ending, 70mm IMAX look, no text",
                ],
            },
        ],
    },
    "ep10": {
        "slug": "irandu_vaanam_explained_time_theory_vs_time_travelers_wife_dark",
        "title": "I Just Watched Irandu Vaanam \u2014 And Its Time Theory Broke Me (vs. The Time Traveler's Wife & DARK)",
        "split_screen_mode": False,
        "ai_video_clips_mode": False,
        "real_clips_overlay_mode": True,
        "chapter_clip_sequence": {
            "1": [("irandu", "vaanam"), ("irandu", "vaanam"), ("irandu", "vaanam"), ("irandu", "vaanam"), ("irandu", "vaanam"), ("irandu", "vaanam")],
            "2": [("time traveler", "wife"), ("time traveler", "wife"), ("dark",), ("dark",), ("time traveler", "wife"), ("irandu", "vaanam"), ("irandu", "vaanam")],
            "3": [("your name",), ("your name",), ("your name",), ("interstellar",), ("interstellar",), ("interstellar",), ("your name",)],
            "4": [("time traveler", "wife"), ("dark",), ("irandu", "vaanam"), ("interstellar",), ("your name",), ("dark",)],
            "5": [("irandu", "vaanam"), ("irandu", "vaanam"), ("time traveler", "wife"), ("your name",), ("irandu", "vaanam")],
        },
        "thumbnail_badge": "IRANDU VAANAM EXPLAINED",
        "thumbnail_headline": [
            "TWO SKIES,",
            "TWO LAWS",
            "OF TIME"
        ],
        "hashtags": "#IranduVaanam #IranduVaanamExplained #TimeTravelTheories #TheTimeTravelersWife #DARKNetflix #YourName #DopamineAndDigital",
        "pinned_comment": "If you could send one 10-second radio message back to yourself 5 years ago, what would you say? And which law of time do you believe \u2014 Fixed Fate (The Time Traveler's Wife) or Changeable Future (Irandu Vaanam)? Drop it below!",
        "tags": [
            "Irandu Vaanam Explained",
            "Irandu Vaanam Ending Explained",
            "Irandu Vaanam Time Theory",
            "Irandu Vaanam Review",
            "Vishnu Vishal Mamitha Baiju",
            "Ram Kumar Irandu Vaanam",
            "The Time Travelers Wife Explained",
            "Novikov Self Consistency Principle",
            "Fixed Timeline vs Mutable Timeline",
            "Butterfly Effect Movies",
            "Your Name Time Theory",
            "DARK Netflix Time Loop",
            "Dopamine and Digital"
        ],
        "sources": [
            [
                "Irandu Vaanam (2026) \u2014 Directed by Ram Kumar, starring Vishnu Vishal & Mamitha Baiju",
                "https://en.wikipedia.org/wiki/Irandu_Vaanam"
            ],
            [
                "Igor Novikov \u2014 Novikov Self-Consistency Principle (Fixed Timeline Physics)",
                "https://en.wikipedia.org/wiki/Novikov_self-consistency_principle"
            ],
            [
                "Edward Lorenz \u2014 The Butterfly Effect & Chaos Theory",
                "https://www.britannica.com/science/butterfly-effect"
            ],
            [
                "The Time Traveler's Wife (2009) & Your Name (2016) \u2014 Cross-Timeline Cinema Analysis",
                "https://www.britannica.com/art/science-fiction-film"
            ]
        ],
        "chapters": [
            {
                "chapter_no": 1,
                "skip_card": True,
                "label": "Why Irandu Vaanam Stayed Stuck in My Head",
                "card_kicker": "CHAPTER 01",
                "card_headline": "TWO SKIES, ONE SOUL",
                "card_sub": "Irandu Vaanam (2017 vs. 2022)",
                "card_accent": [
                    56,
                    189,
                    248
                ],
                "narration": "I recently watched the new Tamil movie Irandu Vaanam \u2014 and honestly, I did not expect a love story to stay stuck in my head for days. I went in expecting a simple romantic drama set in misty Kodaikanal. Instead, I walked out completely rethinking how small moments in our past quietly shape our future. The movie follows Jeeva, played by Vishnu Vishal, living in 2017, and Kayal, played by Mamitha Baiju, living in the exact same village five years later in 2022. They walk the same foggy streets and look up at the same sky \u2014 yet they are separated by an invisible wall of five years. And the moments that genuinely gave me goosebumps were the smallest ones: a tiny sapling Jeeva plants in 2017 growing into the massive tree Kayal leans on in 2022, and a young schoolboy Jeeva helps educate returning five years later as the engineer who saves her. That single scene hit me so deeply \u2014 because it makes you realize that the smallest act of kindness you show today might silently rescue someone years from now.",
                "ai_scenes": [
                    "ultra HD 8k cinematic still, misty Kodaikanal mountain village road at twilight with warm glowing vintage radio tower in soft fog, emotional Tamil cinema aesthetic, teal and warm amber lighting, no text, no faces",
                    "ultra HD 8k poetic cinema still, a small green sapling on the left morphing into a towering sunlit ancient banyan tree on the right across misty hills, timeless ripple of kindness, no text, no faces",
                    "ultra HD 8k atmospheric cinema still, vintage wooden community radio studio microphone glowing with warm tungsten light beside rain-streaked mountain window, nostalgic emotional mood, no text, no faces"
                ]
            },
            {
                "chapter_no": 2,
                "label": "The Mind-Blowing Contrast \u2014 Irandu Vaanam vs. The Time Traveler's Wife & DARK",
                "card_kicker": "CHAPTER 02 \u2014 TWO LAWS",
                "card_headline": "FIXED vs. CHANGEABLE",
                "card_sub": "Novikov Principle vs. The Butterfly Effect",
                "card_accent": [
                    234,
                    179,
                    8
                ],
                "narration": "While watching Irandu Vaanam, one huge question hit me immediately \u2014 because it follows the exact opposite rule of two other famous time-travel stories I love. Think about The Time Traveler's Wife, or Netflix's DARK. In The Time Traveler's Wife, no matter how many times Henry travels back in time, no matter how desperately he tries, he cannot change the future. In physics, that rule has an official name: the Novikov Self-Consistency Principle \u2014 also known as the Fixed Timeline Theory. Under a Fixed Timeline, whatever happened, happened. Your trip to the past was already part of how the future unfolded, so fate is locked in stone. Now look at why Irandu Vaanam feels so emotionally healing in comparison. Irandu Vaanam runs on the Mutable Timeline \u2014 powered by the Butterfly Effect. If Jeeva chooses kindness in 2017, it actually reflects in 2022 and rewrites Kayal's destiny. Where Fixed Timeline movies break your heart with helplessness, Irandu Vaanam gives you hope that empathy can genuinely bend fate.",
                "ai_scenes": [
                    "ultra HD 8k dramatic cinema still, antique brass pocket watch frozen inside cracked dark ice on the left contrasting with warm golden flowing hourglass sand on the right, fixed fate vs changeable future, no text, no faces",
                    "ultra HD 8k moody neo-noir still, glowing circular golden clockwork loop suspended inside a dark misty cavern symbolizing locked predestination, 70mm film look, no text, no faces",
                    "ultra HD 8k uplifting cinematic still, delicate golden butterfly wings glowing in rain-soaked mountain mist sending shimmering ripples across still dark water, butterfly effect symbolism, no text, no faces"
                ]
            },
            {
                "chapter_no": 3,
                "label": "Iconic Movies That Share the Same DNA as Irandu Vaanam",
                "card_kicker": "CHAPTER 03 \u2014 CONNECTIONS",
                "card_headline": "CINEMA THAT BRIDGES TIME",
                "card_sub": "Your Name, The Lake House, Frequency & Interstellar",
                "card_accent": [
                    168,
                    85,
                    247
                ],
                "narration": "If Irandu Vaanam gave you that warm, bittersweet ache in your chest, you will immediately see how it connects to four iconic cross-timeline masterpieces around the world. First, the anime masterpiece Your Name \u2014 two souls separated by three years in the exact same world, rewriting disaster through an invisible thread called Musubi. Second, The Lake House \u2014 two people living in the exact same home two years apart, leaving letters across time just like Kodaikanal's radio link. Third, the 2000 sci-fi thriller Frequency \u2014 where a mysterious radio wave anomaly lets a son in the present talk to his father thirty years in the past to stop a tragedy. And fourth, Interstellar \u2014 which famously argued that love is the one force capable of transcending dimensions of time and space. Even inside Tamil cinema, look at how far we have come \u2014 from fun sci-fi time machines in Indru Netru Naalai and Suriya's 24 to Ram Kumar turning time travel into pure, quiet human healing in Irandu Vaanam.",
                "ai_scenes": [
                    "ultra HD 8k breathtaking twilight sky split by a glowing comet streak above misty mountain silhouettes, dreamy magical realism cinema lighting, warm magenta and indigo dusk, no text, no faces",
                    "ultra HD 8k atmospheric still, solitary glass lakeside house glowing warmly at dusk in gentle rain beside a weathered wooden mailbox on a quiet pier, melancholic romance mood, no text, no faces",
                    "ultra HD 8k epic sci-fi cinema still, glowing golden light waves rippling through a dark cosmic library tesseract symbolizing love transcending time and space, IMAX 70mm look, no text, no faces"
                ]
            },
            {
                "chapter_no": 4,
                "label": "5 Quick Time Theories Every Movie Lover Should Know",
                "card_kicker": "CHAPTER 04 \u2014 5 THEORIES",
                "card_headline": "5 LAWS OF TIME",
                "card_sub": "The Mini-Theories List Behind Your Favorite Films",
                "card_accent": [
                    245,
                    158,
                    11
                ],
                "narration": "To make every time-travel movie you ever watch ten times more fun, here are the five core theories behind all of them in sixty seconds. Number one: the Novikov Self-Consistency Principle \u2014 seen in The Time Traveler's Wife and DARK \u2014 where nothing you do can alter a locked future. Number two: the Butterfly Effect \u2014 seen in Irandu Vaanam and Frequency \u2014 where one tiny action in the past ripples forward to rewrite someone's life. Number three: the Many-Worlds or Branching Theory \u2014 seen in Avengers Endgame \u2014 where changing the past splits reality into a brand-new parallel timeline. Number four: the Block Universe Theory \u2014 the idea in physics that 2017, 2022, and 2026 all exist simultaneously, and our human brain simply reads time one frame at a time. And number five: the Psychological Five-Year Self Theory \u2014 the deeply human truth that you are not the same person you were five years ago, and deep down, every one of us wishes our wiser future self could reach back and comfort who we used to be.",
                "ai_scenes": [
                    "ultra HD 8k cosmic physics cinema still, luminous golden river of time splitting into multiple glowing parallel starry branches against deep midnight space, branching timelines visualization, no text, no faces",
                    "ultra HD 8k surreal cinematic still, glowing transparent glass film frames floating in midair inside a dark hall, past present and future illuminated side by side, block universe concept, no text, no faces",
                    "ultra HD 8k emotional moody still, rain-streaked window at night reflecting two glowing warm streetlamps in misty darkness, quiet introspection and healing mood, 35mm film grain, no text, no faces"
                ]
            },
            {
                "chapter_no": 5,
                "label": "Why You Should Watch Irandu Vaanam (My Final Take)",
                "card_kicker": "CHAPTER 05 \u2014 FINAL TAKE",
                "card_headline": "WATCH THIS MOVIE",
                "card_sub": "Healing across two skies",
                "card_accent": [
                    56,
                    189,
                    248
                ],
                "narration": "That is honestly why I loved Irandu Vaanam so much, and why I genuinely recommend watching it with a quiet mind. It is not trying to confuse you with complicated physics equations. It uses a five-year gap to remind us that trauma isolates us as if we are living under a completely different sky \u2014 and that sometimes, the kindness you put out into the world without expecting anything back is the exact thing that saves someone else on their darkest day. Now I really want to hear from you in the comments: if you could send one ten-second radio message back to yourself five years ago, what would you say? And which theory do you believe in real life \u2014 Fixed Fate like The Time Traveler's Wife, or a Changeable Future like Irandu Vaanam? Subscribe to Dopamine and Digital, and let's keep exploring the stories that stay with us long after the credits roll.",
                "ai_scenes": [
                    "ultra HD 8k serene golden sunrise breaking over misty green Kodaikanal mountain valleys after night rain, warm hopeful light beams piercing soft clouds, uplifting documentary ending, no text, no faces",
                    "ultra HD 8k cozy late-night movie theater silhouette with warm golden projector light beaming onto a starry mountain horizon screen, cinema love letter mood, no text, no faces",
                    "ultra HD 8k calm deep twilight sky over twin misty peaks with first stars glowing softly above the clouds, peaceful reflective outro, no text, no faces"
                ]
            }
        ]
    },
    "ep10_tamil": {
        "slug": "irandu_vaanam_explained_tamil_time_theories_real_voice",
        "title": "Irandu Vaanam (இரண்டு வானம்) Explained in Tamil | Time Travel Theories vs DARK & Time Traveler's Wife",
        "default_language": "ta",
        "local_voice_path": "assets/voice_ep10_tamil_raw.mp3",
        "manual_visual_cues": [
            [0.0, 12.0, "irandu vaanam"],
            [12.0, 18.0, "kodaikanal sky cloud"],
            [18.0, 36.0, "irandu vaanam jeeva kayal"],
            [36.0, 44.0, "radio signal"],
            [44.0, 54.0, "sky cloud vaanam"],
            [54.0, 64.0, "irandu vaanam"],
            [64.0, 76.0, "tree sapling"],
            [76.0, 86.0, "butterfly ripple"],
            [86.0, 98.0, "irandu vaanam"],
            [98.0, 122.0, "time traveler wife"],
            [122.0, 134.0, "dark netflix"],
            [134.0, 146.0, "clock fixed novikov"],
            [146.0, 168.0, "time traveler wife"],
            [168.0, 182.0, "irandu vaanam"],
            [182.0, 192.0, "butterfly ripple"],
            [192.0, 206.0, "irandu vaanam"],
            [206.0, 244.0, "your name anime"],
            [244.0, 258.0, "lake house letter"],
            [258.0, 272.0, "radio frequency signal"],
            [272.0, 294.0, "interstellar"],
            [294.0, 310.0, "irandu vaanam"],
            [310.0, 326.0, "time traveler wife"],
            [326.0, 336.0, "clock fixed novikov"],
            [336.0, 344.0, "dark netflix"],
            [344.0, 354.0, "butterfly ripple"],
            [354.0, 364.0, "irandu vaanam"],
            [364.0, 376.0, "branch parallel loki"],
            [376.0, 386.0, "dark netflix"],
            [386.0, 400.0, "block universe frame brain"],
            [400.0, 412.0, "sky cloud vaanam"],
            [412.0, 435.0, "irandu vaanam"],
        ],
        "voice_keep_segments": [
            [
                2.0,
                20.4
            ],
            [
                24.3,
                106.8
            ],
            [
                110.6,
                177.0
            ],
            [
                184.8,
                429.2
            ],
            [
                436.2,
                440.2
            ],
            [
                453.2,
                473.0
            ]
        ],
        "split_screen_mode": False,
        "ai_video_clips_mode": False,
        "real_clips_overlay_mode": True,
        "chapter_clip_sequence": {
            "1": [
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "irandu",
                    "vaanam"
                ]
            ],
            "2": [
                [
                    "time traveler",
                    "wife"
                ],
                [
                    "time traveler",
                    "wife"
                ],
                [
                    "dark"
                ],
                [
                    "dark"
                ],
                [
                    "time traveler",
                    "wife"
                ],
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "irandu",
                    "vaanam"
                ]
            ],
            "3": [
                [
                    "your name"
                ],
                [
                    "your name"
                ],
                [
                    "your name"
                ],
                [
                    "interstellar"
                ],
                [
                    "interstellar"
                ],
                [
                    "interstellar"
                ],
                [
                    "your name"
                ]
            ],
            "4": [
                [
                    "time traveler",
                    "wife"
                ],
                [
                    "dark"
                ],
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "interstellar"
                ],
                [
                    "your name"
                ],
                [
                    "dark"
                ]
            ],
            "5": [
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "time traveler",
                    "wife"
                ],
                [
                    "your name"
                ],
                [
                    "irandu",
                    "vaanam"
                ]
            ]
        },
        "thumbnail_badge": "TAMIL EXPLAINED",
        "thumbnail_headline": [
            "IRANDU VAANAM",
            "TIME THEORY",
            "EXPLAINED"
        ],
        "hashtags": "#IranduVaanam #IranduVaanamTamil #TamilMovieExplained #TimeTravelTheories #TheTimeTravelersWife #DARKNetflix #YourName #Interstellar #DopamineAndDigital",
        "pinned_comment": "இரண்டு வானம் படத்துல உங்களை ரொம்ப பாதிச்ச சீன் எது? Fixed Timeline (The Time Traveler's Wife) இல்லனா Butterfly Effect (இரண்டு வானம்) — நீங்க எதை நம்புறீங்க? கமெண்ட்ல சொல்லுங்க!",
        "tags": [
            "Irandu Vaanam Explained in Tamil",
            "Irandu Vaanam Review Tamil",
            "Irandu Vaanam Ending Explained Tamil",
            "Irandu Vaanam Time Theory Tamil",
            "Vishnu Vishal Mamitha Baiju",
            "Ram Kumar Irandu Vaanam",
            "Time Travel Theories Explained in Tamil",
            "The Time Travelers Wife Tamil",
            "DARK Series Theory Tamil",
            "Your Name Explained Tamil",
            "Interstellar Tamil",
            "Butterfly Effect Tamil",
            "Dopamine and Digital"
        ],
        "sources": [
            [
                "Irandu Vaanam (2026) — Directed by Ram Kumar, starring Vishnu Vishal & Mamitha Baiju",
                "https://en.wikipedia.org/wiki/Irandu_Vaanam"
            ],
            [
                "Novikov Self-Consistency Principle (Fixed Timeline Theory)",
                "https://en.wikipedia.org/wiki/Novikov_self-consistency_principle"
            ],
            [
                "The Butterfly Effect & Many-Worlds Interpretation",
                "https://www.britannica.com/science/butterfly-effect"
            ]
        ],
        "chapters": [
            {
                "chapter_no": 1,
                "skip_card": True,
                "label": "Irandu Vaanam (2017 vs 2022) & Butterfly Effect",
                "card_kicker": "CHAPTER 01",
                "card_headline": "IRANDU VAANAM",
                "card_sub": "2017 vs 2022",
                "card_accent": [
                    56,
                    189,
                    248
                ],
                "narration": "",
                "ai_scenes": []
            },
            {
                "chapter_no": 2,
                "label": "Fixed Timeline (Time Traveler's Wife & DARK) vs Mutable Timeline",
                "card_kicker": "CHAPTER 02",
                "card_headline": "FIXED vs MUTABLE",
                "card_sub": "Novikov Principle vs Butterfly Effect",
                "card_accent": [
                    234,
                    179,
                    8
                ],
                "narration": "",
                "ai_scenes": []
            },
            {
                "chapter_no": 3,
                "label": "Your Name, The Lake House, Frequency & Interstellar Connections",
                "card_kicker": "CHAPTER 03",
                "card_headline": "GLOBAL CONNECTIONS",
                "card_sub": "Your Name & Interstellar",
                "card_accent": [
                    168,
                    85,
                    247
                ],
                "narration": "",
                "ai_scenes": []
            },
            {
                "chapter_no": 4,
                "label": "5 Mind-Bending Time Travel Theories Explained in Tamil",
                "card_kicker": "CHAPTER 04",
                "card_headline": "5 TIME THEORIES",
                "card_sub": "Novikov, Butterfly, Many-Worlds, Block Universe, 5-Year Self",
                "card_accent": [
                    245,
                    158,
                    11
                ],
                "narration": "",
                "ai_scenes": []
            },
            {
                "chapter_no": 5,
                "label": "Final Thoughts & Subscribe to Dopamine & Digital",
                "card_kicker": "CHAPTER 05",
                "card_headline": "FINAL TAKE",
                "card_sub": "Dopamine & Digital",
                "card_accent": [
                    56,
                    189,
                    248
                ],
                "narration": "",
                "ai_scenes": []
            }
        ]
    },
    "ep10_english": {
        "slug": "5_time_travel_theories_in_cinema_explained_real_voice",
        "title": "5 Time Travel Theories in Cinema Explained (The Time Traveler's Wife, DARK, Irandu Vaanam & Interstellar)",
        "default_language": "en",
        "local_voice_path": "assets/voice_ep10_english_raw.mp4",
        "split_screen_mode": False,
        "ai_video_clips_mode": False,
        "real_clips_overlay_mode": True,
        "chapter_clip_sequence": {
            "1": [
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "irandu",
                    "vaanam"
                ]
            ],
            "2": [
                [
                    "time traveler",
                    "wife"
                ],
                [
                    "time traveler",
                    "wife"
                ],
                [
                    "dark"
                ],
                [
                    "dark"
                ],
                [
                    "time traveler",
                    "wife"
                ],
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "irandu",
                    "vaanam"
                ]
            ],
            "3": [
                [
                    "your name"
                ],
                [
                    "your name"
                ],
                [
                    "your name"
                ],
                [
                    "interstellar"
                ],
                [
                    "interstellar"
                ],
                [
                    "interstellar"
                ],
                [
                    "your name"
                ]
            ],
            "4": [
                [
                    "time traveler",
                    "wife"
                ],
                [
                    "dark"
                ],
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "interstellar"
                ],
                [
                    "your name"
                ],
                [
                    "dark"
                ]
            ],
            "5": [
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "irandu",
                    "vaanam"
                ],
                [
                    "time traveler",
                    "wife"
                ],
                [
                    "your name"
                ],
                [
                    "irandu",
                    "vaanam"
                ]
            ]
        },
        "thumbnail_badge": "5 LAWS OF TIME",
        "thumbnail_headline": [
            "5 TIME TRAVEL",
            "THEORIES",
            "EXPLAINED"
        ],
        "hashtags": "#TimeTravelTheories #TheTimeTravelersWife #DARKNetflix #IranduVaanam #Interstellar #YourName #CinemaPsychology #DopamineAndDigital",
        "pinned_comment": "Which time-travel law do you believe in real life — Fixed Fate (Novikov Principle in The Time Traveler's Wife & DARK), or Changeable Future (Butterfly Effect in Irandu Vaanam)? Drop your pick below!",
        "tags": [
            "5 Time Travel Theories Explained",
            "Time Travel Movies Explained",
            "Novikov Self Consistency Principle",
            "Fixed Timeline vs Mutable Timeline",
            "The Time Travelers Wife Explained",
            "DARK Netflix Time Loop",
            "Irandu Vaanam Explained",
            "Butterfly Effect Movies",
            "Many Worlds Theory Movies",
            "Block Universe Theory Explained",
            "Your Name Time Theory",
            "Interstellar Time Theory",
            "Dopamine and Digital"
        ],
        "sources": [
            [
                "Igor Novikov — Novikov Self-Consistency Principle (Fixed Timeline)",
                "https://en.wikipedia.org/wiki/Novikov_self-consistency_principle"
            ],
            [
                "Edward Lorenz — The Butterfly Effect & Chaos Theory",
                "https://www.britannica.com/science/butterfly-effect"
            ],
            [
                "Irandu Vaanam (2026) — Directed by Ram Kumar",
                "https://en.wikipedia.org/wiki/Irandu_Vaanam"
            ]
        ],
        "chapters": [
            {
                "chapter_no": 1,
                "skip_card": True,
                "label": "Irandu Vaanam & The 5-Year Time Ripple",
                "card_kicker": "CHAPTER 01",
                "card_headline": "TWO SKIES",
                "card_sub": "Irandu Vaanam (2017 vs 2022)",
                "card_accent": [
                    56,
                    189,
                    248
                ],
                "narration": "",
                "ai_scenes": []
            },
            {
                "chapter_no": 2,
                "label": "Fixed Timeline (The Time Traveler's Wife & DARK) vs Mutable Timeline",
                "card_kicker": "CHAPTER 02",
                "card_headline": "FIXED vs MUTABLE",
                "card_sub": "Novikov Principle vs Butterfly Effect",
                "card_accent": [
                    234,
                    179,
                    8
                ],
                "narration": "",
                "ai_scenes": []
            },
            {
                "chapter_no": 3,
                "label": "Your Name, The Lake House, Frequency & Interstellar",
                "card_kicker": "CHAPTER 03",
                "card_headline": "CINEMA CONNECTIONS",
                "card_sub": "Your Name & Interstellar",
                "card_accent": [
                    168,
                    85,
                    247
                ],
                "narration": "",
                "ai_scenes": []
            },
            {
                "chapter_no": 4,
                "label": "The 5 Core Time Travel Theories Explained",
                "card_kicker": "CHAPTER 04",
                "card_headline": "5 TIME THEORIES",
                "card_sub": "Novikov, Butterfly, Many-Worlds, Block Universe, 5-Year Self",
                "card_accent": [
                    245,
                    158,
                    11
                ],
                "narration": "",
                "ai_scenes": []
            },
            {
                "chapter_no": 5,
                "label": "Final Take & Question for Viewers",
                "card_kicker": "CHAPTER 05",
                "card_headline": "FINAL TAKE",
                "card_sub": "Dopamine & Digital",
                "card_accent": [
                    56,
                    189,
                    248
                ],
                "narration": "",
                "ai_scenes": []
            }
        ]
    },
}


def _probe_duration(path: Path) -> float:
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True,
    )
    try:
        return max(0.5, float(p.stdout.strip()))
    except Exception:
        return 4.0


async def _synth_edge_tts(text: str, out_mp3: Path, voice: str = "en-US-ChristopherNeural", rate: str = "+2%") -> float:
    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await comm.save(str(out_mp3))
    return _probe_duration(out_mp3)


def _call_cf_flux_strict(prompt: str, steps: int = 4) -> bytes | None:
    acct = os.getenv("CF_ACCOUNT_ID", "").strip()
    tok = os.getenv("CF_API_TOKEN", "").strip()
    if not acct or not tok:
        return None
    try:
        r = requests.post(
            f"https://api.cloudflare.com/client/v4/accounts/{acct}/ai/run/@cf/black-forest-labs/flux-1-schnell",
            headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
            json={"prompt": prompt[:240], "steps": steps},
            timeout=45,
        )
        if r.status_code != 200:
            logger.warning("Direct CF FLUX HTTP %s (zero stock fallback)", r.status_code)
            return None
        b64 = (r.json().get("result") or {}).get("image")
        return base64.b64decode(b64) if b64 else None
    except Exception as exc:
        logger.warning("Direct CF FLUX failed (%s)", str(exc)[:100])
        return None


def _download_gdrive_clips(folder_url: str, dest_dir: Path) -> tuple[list[Path], Path | None]:
    if not folder_url.strip():
        return [], None
    dest_dir.mkdir(parents=True, exist_ok=True)
    m = re.search(r"/folders/([a-zA-Z0-9_-]+)", folder_url)
    folder_id = m.group(1) if m else folder_url.strip()

    # Try gdown (works cleanly on Anyone-with-link public folders) + Drive API if service account provided
    sa_raw = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
    if sa_raw and folder_id:
        try:
            from google.oauth2 import service_account
            from googleapiclient.http import MediaIoBaseDownload
            creds = service_account.Credentials.from_service_account_info(
                json.loads(sa_raw), scopes=["https://www.googleapis.com/auth/drive.readonly"]
            )
            drive = build("drive", "v3", credentials=creds, cache_discovery=False)
            res = drive.files().list(
                q=f"'{folder_id}' in parents and trashed = false",
                fields="files(id, name, size)", supportsAllDrives=True, includeItemsFromAllDrives=True, pageSize=100,
            ).execute()
            for fmeta in res.get("files", []):
                fname, fid = str(fmeta.get("name", "")), str(fmeta.get("id", ""))
                if Path(fname).suffix.lower() not in (".mp4", ".mov", ".mkv", ".webm", ".jpg", ".jpeg", ".png", ".webp"):
                    continue
                out_p = dest_dir / fname
                req = drive.files().get_media(fileId=fid, supportsAllDrives=True)
                with open(out_p, "wb") as fh:
                    dl = MediaIoBaseDownload(fh, req, chunksize=4 * 1024 * 1024)
                    done = False
                    while not done:
                        _, done = dl.next_chunk()
                logger.info("Downloaded from Drive API: %s", fname)
        except Exception as exc:
            logger.warning("Drive API v3 skipped (%s); trying gdown.", str(exc)[:120])

    vids = sorted(p for p in dest_dir.rglob("*") if p.is_file() and p.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm") and p.stat().st_size > 10_000)
    if not vids:
        try:
            import gdown
            gdown.download_folder(url=folder_url.strip(), output=str(dest_dir), quiet=False, use_cookies=False)
        except Exception as gde:
            logger.warning("gdown.download_folder failed: %s", gde)
        vids = sorted(p for p in dest_dir.rglob("*") if p.is_file() and p.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm") and p.stat().st_size > 10_000)

    imgs = sorted(p for p in dest_dir.rglob("*") if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and p.stat().st_size > 5_000)
    thumb = next((im for im in imgs if "thumb" in im.stem.lower()), imgs[0] if imgs else None)
    logger.info("Downloaded %d Google Drive clips, thumbnail=%s", len(vids), thumb.name if thumb else "None")
    return vids, thumb


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    ):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _render_card(kicker: str, headline: str, sub: str, accent: tuple[int, int, int], out_png: Path) -> Path:
    im = Image.new("RGB", (1920, 1080), (10, 12, 18))
    d = ImageDraw.Draw(im)
    accent = tuple(accent)
    d.rectangle([0, 0, 18, 1080], fill=accent)
    d.text((120, 340), kicker, font=_load_font(42, True), fill=accent)
    d.text((120, 420), headline, font=_load_font(104, True), fill=(255, 255, 255))
    d.text((120, 560), sub, font=_load_font(46, False), fill=(205, 213, 225))
    im.save(out_png)
    return out_png


def _render_thumbnail(hero: Path, badge: str, lines: tuple[str, str, str], out_png: Path) -> Path:
    im = Image.open(hero).convert("RGB")
    sr, dr = im.width / im.height, 1280 / 720
    if sr > dr:
        nw = int(im.height * dr)
        im = im.crop(((im.width - nw) // 2, 0, (im.width - nw) // 2 + nw, im.height))
    else:
        nh = int(im.width / dr)
        im = im.crop((0, (im.height - nh) // 2, im.width, (im.height - nh) // 2 + nh))
    im = ImageEnhance.Contrast(im.resize((1280, 720), Image.Resampling.LANCZOS)).enhance(1.12).convert("RGBA")
    scrim = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    for x in range(740):
        sd.line([(x, 0), (x, 720)], fill=(8, 10, 14, int(215 * (1.0 - (x / 740.0) ** 1.4))))
    im = Image.alpha_composite(im, scrim)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 14, 720], fill=(234, 179, 8, 255))
    bf = _load_font(30, True)
    bb = d.textbbox((0, 0), badge, font=bf)
    d.rounded_rectangle([54, 48, 54 + (bb[2] - bb[0]) + 36, 48 + (bb[3] - bb[1]) + 20], radius=8, fill=(220, 38, 38, 240))
    d.text((72, 56), badge, font=bf, fill=(255, 255, 255, 255))
    hf = _load_font(104, True)
    colors = [(255, 255, 255, 255), (250, 204, 21, 255), (255, 255, 255, 255)]
    y = 148
    for text, col in zip(lines, colors):
        for dx, dy in [(-4, -4), (4, -4), (-4, 4), (4, 4), (0, 6)]:
            d.text((54 + dx, y + dy), text, font=hf, fill=(0, 0, 0, 240))
        d.text((54, y), text, font=hf, fill=col)
        y += 126
    im.convert("RGB").save(out_png, format="PNG", optimize=True)
    return out_png


def _fmt_ass(sec: float) -> str:
    cs = int(round(sec * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _build_ass(chapters: list[dict[str, Any]], durs: list[float], ass_path: Path) -> None:
    hdr = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\n\n"
        "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Default,DejaVu Sans,44,&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,90,90,46,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    ev = []
    cur = 0.0
    for ch, d in zip(chapters, durs):
        words = ch["narration"].split()
        spoken = max(1.0, d - 0.5)
        for i in range(0, len(words), 8):
            chunk = " ".join(words[i : i + 8]).replace("\n", " ")
            st = cur + (i / len(words)) * spoken
            en = cur + (min(i + 8, len(words)) / len(words)) * spoken
            ev.append(f"Dialogue: 0,{_fmt_ass(st)},{_fmt_ass(max(st + 0.3, en))},Default,,0,0,0,,{chunk}")
        cur += d
    ass_path.write_text(hdr + "\n".join(ev) + "\n", encoding="utf-8")


def _render_ai_video_clip(clip_path: Path, dur: float, out_mp4: Path) -> Path:
    """Scale and loop a Wan2GP moving AI cinema .mp4 clip smoothly to 1920x1080 24fps."""
    vf = "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,fps=24,eq=contrast=1.06:saturation=1.05,format=yuv420p"
    subprocess.run(
        [
            "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(clip_path),
            "-t", f"{dur:.3f}", "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-pix_fmt", "yuv420p", "-r", "24", "-an", str(out_mp4),
        ],
        check=True, capture_output=True,
    )
    return out_mp4


def _render_ken_burns(img: Path, dur: float, idx: int, out_mp4: Path) -> Path:
    frames = max(30, int(round(dur * 30)))
    zp = f"zoompan=z='min(zoom+0.0005,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps=30" if idx % 2 == 0 else f"zoompan=z='if(lte(zoom,1.0),1.12,max(1.0,zoom-0.0005))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps=30"
    subprocess.run(
        ["ffmpeg", "-y", "-loop", "1", "-i", str(img), "-vf", f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,{zp},format=yuv420p", "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", str(out_mp4)],
        check=True, capture_output=True, text=True, timeout=180,
    )
    return out_mp4


def _overlay_split_screen(base_mp4: Path, clips: list[Path], spec: dict[str, Any], total_dur: float, work_dir: Path, out_mp4: Path) -> tuple[Path, Path | None]:
    lkw = spec.get("left_keywords", ())
    rkw = spec.get("right_keywords", ())
    left, right, other = [], [], []
    for p in clips:
        low = p.name.lower()
        isl = any(k in low for k in lkw)
        isr = any(k in low for k in rkw)
        if isl and not isr:
            left.append(p)
        elif isr and not isl:
            right.append(p)
        else:
            other.append(p)
    for p in other:
        (left if len(left) <= len(right) else right).append(p)
    if not left:
        h = max(1, len(right) // 2)
        left, right = right[:h], right[h:] or right[:1]
    if not right:
        h = max(1, len(left) // 2)
        left, right = left[:h], left[h:] or left[:1]

    num_pairs = min(24, max(len(left), len(right)))
    usable = max(30.0, total_dur - 12.0)
    pair_dur = round(min(4.2, max(2.4, (usable / max(1, num_pairs)) * 0.62)), 2)
    step = usable / max(1, num_pairs)
    slots = [round(i * step, 2) for i in range(num_pairs)]
    slots[0] = 0.0

    pdir = work_dir / "split_pairs"
    pdir.mkdir(parents=True, exist_ok=True)
    pairs = []
    for i in range(num_pairs):
        lc, rc = left[i % len(left)], right[i % len(right)]
        ld, rd = _probe_duration(lc), _probe_duration(rc)
        ln, rn = min(ld, pair_dur * 1.25), min(rd, pair_dur * 1.25)
        ls, rs = max(0.5, min(1.0, pair_dur / max(0.4, ln))), max(0.5, min(1.0, pair_dur / max(0.4, rn)))
        pm = pdir / f"pair_{i+1:02d}.mp4"
        fc = (
            f"[0:v]fps=30,scale=876:876:force_original_aspect_ratio=increase,crop=876:876,setsar=1,setpts={ls:.3f}*(PTS-STARTPTS),tpad=stop_mode=clone:stop_duration={pair_dur:.2f},trim=0:{pair_dur:.2f},setpts=PTS-STARTPTS[lv];"
            f"[1:v]fps=30,scale=876:876:force_original_aspect_ratio=increase,crop=876:876,setsar=1,setpts={rs:.3f}*(PTS-STARTPTS),tpad=stop_mode=clone:stop_duration={pair_dur:.2f},trim=0:{pair_dur:.2f},setpts=PTS-STARTPTS[rv];"
            f"[lv]pad=880:876:0:0:color=0xEAB308[lvp];[lvp][rv]hstack=inputs=2,pad=1764:884:4:4:color=0xEAB308,format=yuv420p[outv]"
        )
        try:
            subprocess.run(["ffmpeg", "-y", "-t", f"{ln:.2f}", "-i", str(lc), "-t", f"{rn:.2f}", "-i", str(rc), "-filter_complex", fc, "-map", "[outv]", "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "22", str(pm)], check=True, capture_output=True, timeout=60)
            pairs.append((pm, slots[i], pair_dur))
        except Exception as e:
            logger.warning("Pair %d skipped: %s", i + 1, str(e)[:100])
    if not pairs:
        return base_mp4, None

    hero = work_dir / "split_hero.png"
    subprocess.run(["ffmpeg", "-y", "-ss", "1.0", "-i", str(pairs[0][0]), "-frames:v", "1", str(hero)], check=False, capture_output=True)
    cur_in = base_mp4
    for b in range(0, len(pairs), 8):
        batch = pairs[b : b + 8]
        cur_out = out_mp4 if b + 8 >= len(pairs) else work_dir / f"pass_{b}.mp4"
        cmd = ["ffmpeg", "-y", "-i", str(cur_in)]
        for pf, _, _ in batch:
            cmd.extend(["-i", str(pf)])
        fp = [f"[{k}:v]setpts=PTS-STARTPTS+{tl:.2f}/TB[p{k}]" for k, (_, tl, _) in enumerate(batch, 1)]
        prev = "[0:v]"
        for k, (_, tl, dur) in enumerate(batch, 1):
            nxt = "[vout]" if k == len(batch) else f"[v{k}]"
            fp.append(f"{prev}[p{k}]overlay=x=(W-w)/2:y=36:eof_action=pass:enable='between(t,{tl:.2f},{tl+dur:.2f})'{nxt}")
            prev = nxt
        cmd.extend(["-filter_complex", ";".join(fp), "-map", "[vout]", "-map", "0:a:0", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-c:a", "copy", "-movflags", "+faststart", str(cur_out)])
        subprocess.run(cmd, check=True, capture_output=True, timeout=600)
        cur_in = cur_out
    logger.info("Split-screen overlaid %d pairs (%d total clips)!", len(pairs), len(clips))
    return out_mp4, (hero if hero.exists() and hero.stat().st_size > 5000 else None)


def _overlay_real_clips_fullframe(
    base_mp4: Path, gd_clips: list[Path], spec: dict[str, Any], ch_durs: list[float], total_dur: float, work: Path, out_mp4: Path
) -> tuple[Path, Path | None]:
    """Chapter-synced Fair-Use full-frame movie cutter: extracts crisp muted 3.6s cuts per movie at the exact chapter discussing it."""
    usable = [p for p in gd_clips if _probe_duration(p) >= 2.0]
    if not usable:
        shutil.copy2(base_mp4, out_mp4)
        return out_mp4, None

    def _find_clip(kws: tuple[str, ...]) -> Path:
        for kw in kws:
            for p in usable:
                if kw.lower() in p.name.lower():
                    return p
        return usable[0]

    # Build chapter-synced schedule: (start_time_in_doc, source_clip_path, occurrence_index_for_that_clip)
    plan: list[tuple[float, Path]] = []
    ch_kw_map: dict[int, list[tuple[str, ...]]] = spec.get("chapter_clip_sequence") or {}
    cur_t = 0.0
    for ch_idx, cdur in enumerate(ch_durs, 1):
        seq = ch_kw_map.get(ch_idx) or ch_kw_map.get(str(ch_idx))
        if seq:
            # Place cuts evenly across this chapter (skipping chapter card first 3.6s except Ch 1 which starts at 0.3s!)
            first_offset = 0.3 if ch_idx == 1 else 3.8
            usable_span = max(4.0, cdur - first_offset - 2.0)
            n = len(seq)
            for i, kws in enumerate(seq):
                st = round(cur_t + first_offset + (usable_span * i / float(max(1, n))), 2)
                plan.append((st, _find_clip(tuple(kws))))
        else:
            st = round(cur_t + (0.3 if ch_idx == 1 else 4.0), 2)
            plan.append((st, usable[(ch_idx - 1) % len(usable)]))
        cur_t += cdur

    # Count total occurrences per clip so we sample evenly across middle 80% of trailers/movies!
    clip_totals: dict[Path, int] = {}
    for _, cp in plan:
        clip_totals[cp] = clip_totals.get(cp, 0) + 1
    clip_seen: dict[Path, int] = {}

    # Pre-extract tiny 3.6s 1080p muted cuts using fast input-side -ss seeking (low RAM even on full movies!)
    cut_dir = work / "real_cuts"
    cut_dir.mkdir(parents=True, exist_ok=True)
    extracted: list[tuple[float, float, Path]] = []
    hero_thumb: Path | None = None

    for idx, (st, cp) in enumerate(plan):
        cdur = _probe_duration(cp)
        cut_d = min(3.6, max(2.2, cdur - 0.5))
        occ = clip_seen.get(cp, 0)
        clip_seen[cp] = occ + 1
        tot = max(1, clip_totals[cp])
        if cdur > 20.0:
            # Skip studio logos (first 12%) & end credits/cards (last 14%)
            frac = 0.12 + (0.74 * (occ + 0.5) / float(tot))
            ss = round(min(cdur - cut_d - 0.5, max(3.0, cdur * frac)), 2)
        else:
            ss = round(min(max(0.0, cdur - cut_d - 0.1), (occ * 1.3) % max(0.2, cdur - cut_d)), 2)

        seg_p = cut_dir / f"cut_{idx:02d}.mp4"
        vf = (
            f"scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,fps=24,"
            f"eq=contrast=1.05:saturation=1.06,fade=t=in:st=0:d=0.2,fade=t=out:st={max(0.1, cut_d-0.2):.2f}:d=0.2,format=yuv420p"
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-ss", f"{ss:.2f}", "-i", str(cp), "-t", f"{cut_d:.2f}",
                "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-an", str(seg_p)
            ],
            check=True, capture_output=True, timeout=90,
        )
        extracted.append((st, cut_d, seg_p))
        if hero_thumb is None and idx == 1:
            tp = work / "img" / "hero_real_thumb.png"
            subprocess.run(["ffmpeg", "-y", "-ss", "1.2", "-i", str(seg_p), "-frames:v", "1", "-vf", "scale=1280:720", str(tp)], check=False, capture_output=True)
            if tp.exists() and tp.stat().st_size > 4000:
                hero_thumb = tp

    # Overlay pre-extracted cuts cleanly in chunks of 10 to keep FFmpeg memory super light
    cur_base = base_mp4
    chunk_size = 10
    for c_i in range(0, len(extracted), chunk_size):
        batch = extracted[c_i : c_i + chunk_size]
        step_out = work / f"overlay_pass_{c_i}.mp4"
        inputs = ["-i", str(cur_base)]
        fc_parts = []
        v_cur = "[0:v]"
        for j, (st, cut_d, seg_p) in enumerate(batch):
            inputs += ["-i", str(seg_p)]
            in_idx = j + 1
            lbl = f"s{j}"
            nxt = f"v{j}"
            fc_parts.append(f"[{in_idx}:v]setpts=PTS-STARTPTS+{st:.2f}/TB[{lbl}]")
            fc_parts.append(f"{v_cur}[{lbl}]overlay=0:0:enable='between(t,{st:.2f},{st+cut_d:.2f})':eof_action=pass[{nxt}]")
            v_cur = f"[{nxt}]"
        subprocess.run(
            [
                "ffmpeg", "-y", *inputs, "-filter_complex", ";".join(fc_parts),
                "-map", v_cur, "-map", "0:a:0",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(step_out),
            ],
            check=True, capture_output=True, timeout=600,
        )
        cur_base = step_out

    shutil.move(str(cur_base), str(out_mp4))
    logger.info("Overlaid %d chapter-synced Fair-Use movie cuts across %.1fs video.", len(extracted), total_dur)
    return out_mp4, hero_thumb


def _generate_14_localizations(title: str, desc: str) -> dict[str, dict[str, str]]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return {}
    try:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=api_key)
        langs = ", ".join(f'"{k}" ({v})' for k, v in TARGET_LOCALIZATION_LANGS.items())
        prompt = f"Translate this YouTube Title (<92 chars) and Description naturally into JSON mapping {langs} to {{\"title\":\"...\",\"description\":\"...\"}}.\nTITLE: {title}\nDESCRIPTION: {desc[:1200]}"
        raw = ""
        for m in ("gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.8-flash"):
            try:
                resp = client.models.generate_content(model=m, contents=prompt, config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2))
                if (resp.text or "").strip():
                    raw = resp.text.strip()
                    break
            except Exception as me:
                logger.warning("Localization model %s failed: %s", m, str(me)[:120])
        if not raw:
            return {}
        data, _ = json.JSONDecoder().raw_decode(raw.lstrip())
        def _clean_yt(s: str, lim: int) -> str:
            return re.sub(r"[<>]", "", str(s)).strip()[:lim]
        out = {k: {"title": _clean_yt(data[k]["title"], 95), "description": _clean_yt(data[k].get("description") or desc, 4700)} for k in TARGET_LOCALIZATION_LANGS if isinstance(data.get(k), dict) and _clean_yt(data[k].get("title", ""), 95)}
        logger.info("Generated %d localized Titles & Descriptions.", len(out))
        return out
    except Exception as exc:
        logger.warning("Localization skipped: %s", exc)
        return {}


def _find_human_voice(gdrive_dir: Path) -> Path | None:
    """Locate a user-recorded voiceover file (voice.mp3 / voice.m4a / voice.wav / etc.) inside downloaded Drive dir."""
    if not gdrive_dir.exists():
        return None
    audio_exts = {".mp3", ".m4a", ".wav", ".ogg", ".aac", ".flac", ".opus"}
    cands = [p for p in gdrive_dir.rglob("*") if p.is_file() and p.suffix.lower() in audio_exts]
    if not cands:
        return None
    # Prefer a file with 'voice' or 'audio' or 'narration' in the name, otherwise largest audio file
    for p in sorted(cands, key=lambda x: x.stat().st_size, reverse=True):
        if any(k in p.name.lower() for k in ("voice", "narration", "audio", "record", "mic")):
            return p
    return max(cands, key=lambda x: x.stat().st_size)


def _polish_human_voice(src_audio: Path, out_wav: Path, keep_segments: list[tuple[float, float]] | None = None) -> float:
    """Studio-clean a human voice recording: surgical stumble/sigh cuts, silence tightening, denoise, vocal EQ, compression & -15 LUFS."""
    work_in = src_audio
    if keep_segments:
        # Cut exact clean speech segments with tiny 40ms micro-fades to eliminate clicks/stumbles/sighs
        parts = []
        lbls = []
        for idx, (s_t, e_t) in enumerate(keep_segments):
            dur = max(0.2, e_t - s_t)
            f_out = max(0.0, dur - 0.04)
            parts.append(f"[0:a]atrim=start={s_t:.2f}:end={e_t:.2f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.04,afade=t=out:st={f_out:.2f}:d=0.04[a{idx}]")
            lbls.append(f"[a{idx}]")
        fc = ";".join(parts) + f";{''.join(lbls)}concat=n={len(lbls)}:v=0:a=1[aout]"
        trimmed = out_wav.parent / "voice_trimmed.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(src_audio), "-filter_complex", fc, "-map", "[aout]", "-ar", "44100", "-ac", "2", str(trimmed)],
            check=True, capture_output=True, timeout=300,
        )
        work_in = trimmed
        logger.info("Applied %d surgical voice cuts -> %.1fs", len(keep_segments), _probe_duration(trimmed))

    # Remove long empty silences (>0.70s) while keeping natural short breaths, then apply studio podcast mastering chain
    af = (
        "highpass=f=85,lowpass=f=12500,afftdn=nf=-25,"
        "silenceremove=start_periods=1:start_duration=0.1:start_threshold=-38dB:"
        "stop_periods=-1:stop_duration=0.70:stop_threshold=-36dB:detection=peak,"
        "equalizer=f=220:t=q:w=1.2:g=2,equalizer=f=3200:t=q:w=1.4:g=2.5,"
        "acompressor=threshold=-18dB:ratio=3:attack=5:release=60,"
        "loudnorm=I=-15:TP=-1.5:LRA=9"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(work_in), "-af", af, "-ar", "44100", "-ac", "2", str(out_wav)],
        check=True, capture_output=True, timeout=300,
    )
    final_d = _probe_duration(out_wav)
    logger.info("Studio-polished & silence-cleaned human voice: %.1fs", final_d)
    return final_d


OBJECT_CUTAWAY_RULES: list[tuple[str, tuple[str, ...], str]] = [
    (
        "radio",
        ("radio", "frequency", "signal", "fm", "broadcast", "walkie", "ரேடியோ", "சிக்னல்"),
        "ultra HD 8k cinematic close-up still, vintage glowing warm amber FM radio tuner dial with luminous blue frequency waves pulsing in misty dark night room, mysterious sci-fi atmosphere, 35mm film grain, no text",
    ),
    (
        "sky_cloud",
        ("cloud", "clouds", "sky", "skies", "vaanam", "kodaikanal", "fog", "mist", "வானம்", "பனி", "மேகம்"),
        "ultra HD 8k breathtaking cinematic wide still, dramatic split twin skies above misty Kodaikanal mountain clouds, twilight golden sunlight on left merging into starry indigo night clouds on right, poetic cinema mood, no text",
    ),
    (
        "tree_sapling",
        ("sapling", "plant", "tree", "trees", "seed", "மரம்", "செடி"),
        "ultra HD 8k poetic cinematic still, small glowing green sapling planted in dark forest soil transitioning into a massive ancient sunlit tree surrounded by misty hills, emotional time-passage symbolism, no text",
    ),
    (
        "butterfly",
        ("butterfly", "ripple", "ripples", "tiny", "tiniest", "பட்டாம்பூச்சி"),
        "ultra HD 8k dramatic macro cinema still, luminous golden butterfly hovering above dark mirror-still rain water sending glowing concentric ripples outward in slow motion, butterfly effect symbolism, no text",
    ),
    (
        "clock_fixed",
        ("clock", "watch", "novikov", "fixed", "destiny", "fate", "24", "கடிகாரம்", "விதி"),
        "ultra HD 8k moody neo-noir macro still, intricate antique brass pocket watch frozen inside cracked translucent dark ice with glowing golden clockwork gears beneath, fixed timeline symbolism, 70mm film, no text",
    ),
    (
        "branch_multiverse",
        ("branch", "branching", "parallel", "many worlds", "many-worlds", "multiverse", "loki", "endgame", "பேரலல்"),
        "ultra HD 8k epic cosmic sci-fi still, luminous golden river of time splitting into multiple glowing parallel starry timeline branches across deep dark space, multiverse branching visualization, IMAX look, no text",
    ),
    (
        "block_brain",
        ("block universe", "block", "frame", "frames", "brain", "mind", "மூளை", "ஃப்ரேம்"),
        "ultra HD 8k surreal cinematic still, glowing transparent cinema film frames showing past 2017 present 2022 and future floating side by side inside a dark atmospheric hall, block universe concept, no text",
    ),
    (
        "lake_letter",
        ("lake house", "lake", "letter", "letters", "mailbox", "லெட்டர்"),
        "ultra HD 8k atmospheric romantic drama still, solitary glowing glass house beside a misty twilight lake with a weathered wooden mailbox on a rain-wet pier, melancholic timeless romance mood, no text",
    ),
]

MOVIE_DETECTION_RULES: list[tuple[tuple[str, ...], tuple[str, ...]]] = [
    (("time traveler", "time traveller", "traveler's wife", "traveller's wife", "henry", "wife"), ("time traveler", "wife")),
    (("dark", "netflix", "winden", "jonas", "டார்க்"), ("dark",)),
    (("your name", "kimi no", "anime", "animated", "2016", "யுவர் நேம்"), ("your name",)),
    (("interstellar", "love transcends", "tesseract", "இன்டர்ஸ்டெல்லர்"), ("interstellar",)),
    (("irandu", "vaanam", "vanam", "jeeva", "kayal", "vishnu", "mamitha", "ramkumar", "ram kumar", "இரண்டு", "ஜீவா", "கயல்"), ("irandu", "vaanam")),
]


def _transcribe_with_whisper(audio_wav: Path, lang_hint: str = "en") -> list[tuple[float, float, str]]:
    """Run fast local CPU faster-whisper using a 16kHz float32 numpy array (bypasses PyAV metadata_errors bug 100%)."""
    try:
        import wave
        import numpy as np
        from faster_whisper import WhisperModel

        wav16 = audio_wav.parent / "whisper_16k_mono.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(audio_wav), "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(wav16)],
            check=True, capture_output=True, timeout=120,
        )
        with wave.open(str(wav16), "rb") as wf:
            pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0

        model_name = "base"  # Fast ~15-30s on GitHub Actions CPU for both English and Tamil!
        logger.info("Running faster-whisper (%s, lang=%s, %.1fs PCM) for exact voice-to-visual timestamp sync...", model_name, lang_hint, len(pcm) / 16000.0)
        model = WhisperModel(model_name, device="cpu", compute_type="int8")
        segs_iter, _ = model.transcribe(pcm, beam_size=1, vad_filter=True)
        out = [(float(s.start), float(s.end), str(s.text or "").strip()) for s in segs_iter if str(s.text or "").strip()]
        logger.info("Whisper transcribed %d timestamped speech segments! First 3: %s", len(out), [(round(s, 1), round(e, 1), t[:45]) for s, e, t in out[:3]])
        return out
    except Exception as exc:
        logger.warning("Whisper transcription skipped (%s) — falling back to proportional timeline.", str(exc)[:140])
        return []


def _trim_prep_intro_if_detected(polished_wav: Path, segs: list[tuple[float, float, str]]) -> tuple[float, list[tuple[float, float, str]]]:
    """If speaker says prep phrases like 'ok i will start' / 'okay let me start' in first 18s, trim cleanly AFTER it!"""
    prep_phrases = (
        "i will start", "i'll start", "will start", "let's start", "let me start",
        "start now", "start pannalam", "okay start", "ok start", "testing", "one two three", "you can take it", "here after", "hereafter", "how this will go",
    )
    trim_at = 0.0
    for st, en, txt in segs:
        if st > 18.0:
            break
        low = txt.lower()
        if any(p in low for p in prep_phrases):
            trim_at = max(trim_at, en + 0.05)
            logger.info("Auto-trimming prep intro phrase [%.2fs-%.2fs]: '%s'", st, en, txt[:80])
    if trim_at <= 0.1:
        return _probe_duration(polished_wav), segs

    trimmed_wav = polished_wav.parent / "human_voice_no_prep.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-ss", f"{trim_at:.2f}", "-i", str(polished_wav), "-af", "afade=t=in:st=0:d=0.05", "-ar", "44100", "-ac", "2", str(trimmed_wav)],
        check=True, capture_output=True, timeout=180,
    )
    shutil.move(str(trimmed_wav), str(polished_wav))
    new_segs = [(max(0.0, s - trim_at), max(0.0, e - trim_at), t) for s, e, t in segs if e > trim_at + 0.1]
    new_dur = _probe_duration(polished_wav)
    logger.info("Trimmed %.2fs prep intro -> clean voice duration %.1fs", trim_at, new_dur)
    return new_dur, new_segs


def _build_continuous_real_cuts_video(
    polished_voice: Path, voice_dur: float, gd_clips: list[Path], spec: dict[str, Any], work: Path, final_mp4: Path
) -> tuple[Path, Path | None]:
    """Whisper-synced Visual Director: switches to the EXACT movie mentioned + UHD FLUX object cutaways (radio, cloud, tree, butterfly, clock, etc.)!"""
    usable = [p for p in gd_clips if _probe_duration(p) >= 2.0]
    if not usable:
        raise RuntimeError("No usable video clips found for human voice build.")

    def _find_clip(kws: tuple[str, ...]) -> Path:
        for kw in kws:
            for p in usable:
                if kw.lower() in p.name.lower():
                    return p
        return usable[0]

    # 1. Use exact manual_visual_cues if provided (instant, 100% accurate for Tamil!), otherwise transcribe with Whisper!
    manual_cues = spec.get("manual_visual_cues") or []
    segs: list[tuple[float, float, str]] = []
    if manual_cues:
        logger.info("Using %d exact hand-synced visual cues (movie + UHD object cutaways) — skipping slow CPU Whisper!", len(manual_cues))
        segs = [(float(s), float(e), str(kw)) for s, e, kw in manual_cues]
    else:
        lang_hint = str(spec.get("default_language", "en"))
        segs = _transcribe_with_whisper(polished_voice, lang_hint=lang_hint)
        if segs:
            voice_dur, segs = _trim_prep_intro_if_detected(polished_voice, segs)

    # 2. Pre-generate UHD FLUX object cutaway images (cached once per concept so radio/cloud/tree/butterfly/clock look crisp!)
    obj_img_cache: dict[str, Path] = {}
    obj_dir = work / "obj_cutaways"
    obj_dir.mkdir(parents=True, exist_ok=True)

    def _get_object_image(obj_key: str, prompt: str) -> Path | None:
        if obj_key in obj_img_cache:
            return obj_img_cache[obj_key]
        out_p = obj_dir / f"{obj_key}.png"
        raw_b = _call_cf_flux_strict(prompt, steps=4)
        if raw_b:
            out_p.write_bytes(raw_b)
            obj_img_cache[obj_key] = out_p
            logger.info("Generated UHD object cutaway image for '%s'", obj_key)
            return out_p
        return None

    # 3. Build exact second-by-second visual plan (~4.0s visual beats) guided by Whisper transcript!
    beat_target = 4.0
    n_beats = max(10, int(voice_dur / beat_target) + 1)
    plan: list[tuple[str, Any, float]] = []  # ("movie", Path, dur) or ("object", (obj_key, prompt), dur)

    active_movie: Path = _find_clip(("irandu", "vaanam"))
    last_obj_key: str | None = None
    rem = voice_dur
    cur_t = 0.0

    for b_i in range(n_beats):
        if rem <= 0.25:
            break
        bdur = min(rem, beat_target)
        win_end = cur_t + bdur
        # Gather all spoken words overlapping this exact time window [cur_t, win_end]
        win_text = " ".join(t for s, e, t in segs if e >= cur_t - 0.3 and s <= win_end + 0.3).lower()

        # Check if speaker switched to a specific movie right here!
        for trigger_kws, file_kws in MOVIE_DETECTION_RULES:
            if any(tk in win_text for tk in trigger_kws):
                active_movie = _find_clip(file_kws)
                break

        # Check if speaker mentioned a visual object/concept (radio, cloud, tree, butterfly, clock, parallel, brain, lake house)
        matched_obj = None
        for obj_key, obj_kws, obj_prompt in OBJECT_CUTAWAY_RULES:
            if any(ok in win_text for ok in obj_kws):
                if obj_key != last_obj_key:  # Avoid repeating same object back-to-back!
                    matched_obj = (obj_key, obj_prompt)
                break

        if matched_obj is not None:
            plan.append(("object", matched_obj, bdur))
            last_obj_key = matched_obj[0]
        else:
            plan.append(("movie", active_movie, bdur))
            last_obj_key = None

        cur_t += bdur
        rem -= bdur

    # Count movie occurrences so we sample fresh timestamps across the middle 76% of each movie/trailer
    totals: dict[Path, int] = {}
    for kind, item, _ in plan:
        if kind == "movie":
            totals[item] = totals.get(item, 0) + 1
    seen: dict[Path, int] = {}

    cut_dir = work / "voice_cuts"
    cut_dir.mkdir(parents=True, exist_ok=True)
    seg_files: list[Path] = []
    hero_thumb: Path | None = None
    obj_count = 0

    for idx, (kind, item, seg_d) in enumerate(plan):
        seg_p = cut_dir / f"seg_{idx:03d}.mp4"
        if kind == "object":
            obj_key, obj_prompt = item
            img_p = _get_object_image(obj_key, obj_prompt)
            if img_p and img_p.exists():
                _render_ken_burns(img_p, seg_d, idx, seg_p)
                seg_files.append(seg_p)
                obj_count += 1
                continue
            # Fallback to active movie clip if FLUX unavailable
            cp = active_movie
        else:
            cp = item

        cdur = _probe_duration(cp)
        occ = seen.get(cp, 0)
        seen[cp] = occ + 1
        tot = max(1, totals.get(cp, 1))
        if cdur > 20.0:
            frac = 0.11 + (0.76 * (occ + 0.5) / float(tot))
            ss = round(min(cdur - seg_d - 0.4, max(2.5, cdur * frac)), 2)
        else:
            ss = round(min(max(0.0, cdur - seg_d - 0.1), (occ * 1.3) % max(0.2, cdur - seg_d)), 2)

        vf = (
            "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,"
            "crop=1920:1080,fps=24,eq=contrast=1.05:saturation=1.06,format=yuv420p"
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-ss", f"{ss:.2f}", "-i", str(cp), "-t", f"{seg_d:.3f}",
                "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                "-pix_fmt", "yuv420p", "-r", "24", "-an", str(seg_p),
            ],
            check=True, capture_output=True, timeout=90,
        )
        seg_files.append(seg_p)
        if hero_thumb is None and idx <= 2 and kind == "movie":
            tp = work / "img" / "hero_real_thumb.png"
            subprocess.run(["ffmpeg", "-y", "-ss", "1.0", "-i", str(seg_p), "-frames:v", "1", "-vf", "scale=1280:720", str(tp)], check=False, capture_output=True)
            if tp.exists() and tp.stat().st_size > 4000:
                hero_thumb = tp

    clist = work / "voice_cuts_list.txt"
    clist.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in seg_files) + "\n", encoding="utf-8")
    concat_vid = work / "voice_concat.mp4"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(clist), "-c", "copy", str(concat_vid)], check=True, capture_output=True)

    bgm_name = spec.get("bgm_path", "assets/curiosity_mystery_bgm.wav")
    amb_wav = Path(bgm_name) if Path(bgm_name).exists() else Path("assets/dark_ambient_bg.wav")
    bgm_vol = float(spec.get("bgm_volume", 0.42))
    if amb_wav.exists():
        fc = (
            f"[1:a]asplit=2[v_main][v_sc];"
            f"[2:a]aloop=loop=-1:size=2e+09,atrim=0:{voice_dur:.2f},volume={bgm_vol:.3f},"
            f"afade=t=in:st=0:d=1.5,afade=t=out:st={max(1.0, voice_dur-3.5):.2f}:d=3.5[bed_raw];"
            f"[bed_raw][v_sc]sidechaincompress=threshold=0.045:ratio=2.8:attack=15:release=220:makeup=1[bed_ducked];"
            f"[v_main][bed_ducked]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[aout]"
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(concat_vid), "-i", str(polished_voice), "-i", str(amb_wav),
                "-filter_complex", fc, "-map", "0:v:0", "-map", "[aout]",
                "-t", f"{voice_dur:.2f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-movflags", "+faststart", str(final_mp4),
            ],
            check=True, capture_output=True, timeout=600,
        )
    else:
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(concat_vid), "-i", str(polished_voice),
                "-map", "0:v:0", "-map", "1:a:0",
                "-t", f"{voice_dur:.2f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-movflags", "+faststart", str(final_mp4),
            ],
            check=True, capture_output=True, timeout=600,
        )
    logger.info("Built Whisper-synced documentary: %d total segments (%d UHD object cutaways + %d matched movie cuts) across %.1fs.", len(seg_files), obj_count, len(seg_files) - obj_count, voice_dur)
    return final_mp4, hero_thumb


def main() -> None:
    ep_id = os.getenv("EPISODE_ID", "ep8").strip().lower()
    spec = EPISODES[ep_id]
    privacy = os.getenv("PRIVACY_STATUS", "public").strip().lower()
    gdrive_url = os.getenv("GDRIVE_CLIPS_URL", "").strip()

    out_root = Path("output/longform_cinema")
    work = out_root / "_work"
    for d in (out_root, work, work / "voice", work / "img", work / "clips"):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Pre-fetch Google Drive real clips
    gd_clips, gd_thumb = _download_gdrive_clips(gdrive_url, work / "gdrive")
    prefix = str(spec.get("clip_filename_prefix") or "").strip()
    if prefix and gd_clips:
        filtered = sorted([p for p in gd_clips if prefix in p.name], key=lambda p: p.name)
        if filtered:
            logger.info("Filtered Google Drive clips by '%s': %d -> %d clips (in scene order)", prefix, len(gd_clips), len(filtered))
            gd_clips = filtered
    else:
        gd_clips = sorted(gd_clips, key=lambda p: p.name)

    # 1b. Check if user uploaded their own REAL HUMAN VOICE (voice.mp3 / voice.m4a / voice.wav) in Google Drive!
    chapters = spec["chapters"]
    final_mp4 = out_root / f"{spec['slug']}.mp4"
    local_vp = Path(spec["local_voice_path"]) if spec.get("local_voice_path") else None
    human_voice_src = local_vp if (local_vp and local_vp.exists()) else _find_human_voice(work / "gdrive")
    using_human_voice = False
    hero_ai = None

    if human_voice_src and gd_clips:
        using_human_voice = True
        logger.info("REAL HUMAN VOICE DETECTED: %s — skipping Edge-TTS and building continuous real-cuts edit!", human_voice_src.name)
        polished = work / "voice" / "human_voice_polished.wav"
        keep_segs = spec.get("voice_keep_segments")
        total_dur = round(_polish_human_voice(human_voice_src, polished, keep_segments=keep_segs), 2)
        ch_durs = [round(total_dur / float(len(chapters)), 2) for _ in chapters]
        _, hv_thumb = _build_continuous_real_cuts_video(polished, total_dur, gd_clips, spec, work, final_mp4)
        if gd_thumb is None and hv_thumb is not None:
            gd_thumb = hv_thumb
    else:
        # 2. Synthesize Edge-TTS per chapter (0 quota limits!)
        ch_mp3s, ch_durs = [], []
        for ch in chapters:
            mp3 = work / "voice" / f"ch_{ch['chapter_no']:02d}.mp3"
            d = asyncio.run(_synth_edge_tts(ch["narration"], mp3))
            ch_mp3s.append(mp3)
            ch_durs.append(round(d + 0.5, 3))
            logger.info("Ch %d Edge-TTS: %.2fs", ch["chapter_no"], d)
        total_dur = round(sum(ch_durs), 2)

        # 3. Render 16:9 scenes (Direct CF FLUX -> Real Clip Frame -> Dark Chapter Card; ZERO Openverse!)
        ch_vids = []
        hero_ai = None
        g_idx = 0
        for ch, mp3, cdur in zip(chapters, ch_mp3s, ch_durs):
            cno = ch["chapter_no"]
            skip_card = bool(ch.get("skip_card", False))
            card_d = 0.0 if skip_card else 3.4
            rem = max(4.0, cdur - card_d)
            prompts = ch["ai_scenes"]
            seg_durs = [round(rem / len(prompts), 3) for _ in range(len(prompts) - 1)]
            seg_durs.append(round(cdur - card_d - sum(seg_durs), 3))
            segs = []
            if not skip_card:
                cp = _render_card(ch["card_kicker"], ch["card_headline"], ch["card_sub"], ch["card_accent"], work / "img" / f"c{cno}_card.png")
                segs.append(_render_ken_burns(cp, card_d, 0, work / "clips" / f"c{cno}_card.mp4"))
            for idx, (pr, sd) in enumerate(zip(prompts, seg_durs), 1):
                if spec.get("ai_video_clips_mode") and gd_clips:
                    cl = gd_clips[g_idx % len(gd_clips)]
                    seg_out = work / "clips" / f"c{cno}_{idx}.mp4"
                    _render_ai_video_clip(cl, sd, seg_out)
                    if hero_ai is None and cno == 1 and idx == 1:
                        hero_p = work / "img" / "hero_ai_clip_frame.png"
                        subprocess.run(["ffmpeg", "-y", "-ss", "0.8", "-i", str(cl), "-frames:v", "1", "-vf", "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720", str(hero_p)], check=False, capture_output=True)
                        if hero_p.exists() and hero_p.stat().st_size > 3000:
                            hero_ai = hero_p
                    segs.append(seg_out)
                    g_idx += 1
                    continue
                ip = work / "img" / f"c{cno}_{idx}.png"
                raw_b = _call_cf_flux_strict(pr, steps=4)
                if raw_b:
                    ip.write_bytes(raw_b)
                elif gd_clips:
                    cl = gd_clips[g_idx % len(gd_clips)]
                    ts = round(min(max(0.5, _probe_duration(cl) - 0.5), 0.8 + (g_idx * 1.3) % max(0.5, _probe_duration(cl) - 1.0)), 2)
                    subprocess.run(["ffmpeg", "-y", "-ss", f"{ts:.2f}", "-i", str(cl), "-frames:v", "1", "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,eq=brightness=-0.08:contrast=1.08", str(ip)], check=False, capture_output=True)
                if not ip.exists() or ip.stat().st_size < 3000:
                    _render_card(ch["card_kicker"], ch["card_headline"], ch["card_sub"], ch["card_accent"], ip)
                if hero_ai is None and cno == 1 and idx == 1:
                    hero_ai = ip
                segs.append(_render_ken_burns(ip, sd, g_idx, work / "clips" / f"c{cno}_{idx}.mp4"))
                g_idx += 1

            clist = work / f"c{cno}_list.txt"
            clist.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in segs) + "\n", encoding="utf-8")
            sil = work / "clips" / f"c{cno}_sil.mp4"
            subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(clist), "-c", "copy", str(sil)], check=True, capture_output=True)
            mux = work / "clips" / f"c{cno}_mux.mp4"
            subprocess.run(["ffmpeg", "-y", "-i", str(sil), "-i", str(mp3), "-filter_complex", f"[1:a]apad=whole_dur={cdur:.3f},atrim=0:{cdur:.3f},asetpts=PTS-STARTPTS[aout]", "-map", "0:v:0", "-map", "[aout]", "-t", f"{cdur:.3f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", str(mux)], check=True, capture_output=True)
            ch_vids.append(mux)

        flist = work / "full_list.txt"
        flist.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in ch_vids) + "\n", encoding="utf-8")
        pre = work / "pre_sub.mp4"
        subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(flist), "-c", "copy", str(pre)], check=True, capture_output=True)

        ass = work / "captions.ass"
        _build_ass(chapters, ch_durs, ass)
        final_mp4 = out_root / f"{spec['slug']}.mp4"
        amb_wav = Path("assets/dark_ambient_bg.wav")
        ass_esc = ass.resolve().as_posix().replace(":", "\\:")
        if amb_wav.exists():
            fc = f"[0:v]ass='{ass_esc}'[vout];[1:a]aloop=loop=-1:size=2e+09,atrim=0:{total_dur:.2f},volume=0.10,afade=t=in:st=0:d=2,afade=t=out:st={max(1.0,total_dur-4):.2f}:d=4[bed];[0:a:0][bed]amix=inputs=2:duration=first:normalize=0[aout]"
            subprocess.run(["ffmpeg", "-y", "-i", str(pre), "-i", str(amb_wav), "-filter_complex", fc, "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final_mp4)], check=True, capture_output=True, timeout=600)
        else:
            subprocess.run(["ffmpeg", "-y", "-i", str(pre), "-vf", f"ass='{ass_esc}'", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(final_mp4)], check=True, capture_output=True, timeout=600)

        # 4. Split-screen overlay if Google Drive clips present
        if gd_clips and spec.get("split_screen_mode"):
            hyb = work / "hybrid.mp4"
            _, sp_thumb = _overlay_split_screen(final_mp4, gd_clips, spec, total_dur, work, hyb)
            shutil.move(str(hyb), str(final_mp4))
            if gd_thumb is None and sp_thumb is not None:
                gd_thumb = sp_thumb
        elif gd_clips and spec.get("real_clips_overlay_mode"):
            hyb = work / "hybrid_real.mp4"
            _, real_thumb = _overlay_real_clips_fullframe(final_mp4, gd_clips, spec, ch_durs, total_dur, work, hyb)
            shutil.move(str(hyb), str(final_mp4))
            if gd_thumb is None and real_thumb is not None:
                gd_thumb = real_thumb


    # 5. Build custom 1280x720 thumbnail
    thumb_png = out_root / f"{spec['slug']}_thumb.png"
    _render_thumbnail(gd_thumb or hero_ai, spec["thumbnail_badge"], spec["thumbnail_headline"], thumb_png)

    # 6. Build chapters description + 14-language localization + YouTube Upload + Thumbnail + Pinned Comment
    ch_lines = []
    cur = 0.0
    for ch, d in zip(chapters, ch_durs):
        mm, ss = divmod(int(cur), 60)
        ch_lines.append(f"{mm}:{ss:02d} {ch['label']}")
        cur += d
    src_lines = "\n".join(f"- {t}: {u}" for t, u in spec["sources"])
    hashtags = spec.get("hashtags", "#CinemaPsychology #MoviePsychology #DopamineAndDigital")
    vis_note = "100% original AI cinema visuals crafted with Wan2GP." if spec.get("ai_video_clips_mode") else "AI-generated cinema illustrations combined with brief muted film commentary excerpts under Fair Use."
    desc = f"{spec['title']} — Cinema Psychology Deep-Dive on Dopamine & Digital.\n\nChapters:\n" + "\n".join(ch_lines) + f"\n\nSources:\n{src_lines}\n\nVisuals: {vis_note}\n\n{hashtags}"

    locs = _generate_14_localizations(spec["title"], desc)
    creds = Credentials.from_authorized_user_file("data/youtube_token.json")
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)

    body: dict[str, Any] = {
        "snippet": {
            "title": spec["title"][:98], "description": desc[:4900], "tags": spec["tags"],
            "categoryId": "24", "defaultLanguage": spec.get("default_language", "en"), "defaultAudioLanguage": spec.get("default_language", "en"),
        },
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": (not using_human_voice)},
    }
    part = "snippet,status"
    if locs:
        body["localizations"] = locs
        part = "snippet,status,localizations"

    media = MediaFileUpload(str(final_mp4), mimetype="video/mp4", chunksize=4 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part=part, body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    url = f"https://www.youtube.com/watch?v={vid}"
    logger.info("PUBLISHED LONG-FORM CINEMA VIDEO: %s (locs=%d)", url, len(locs))
    old_vid = os.getenv("DELETE_OLD_VIDEO_ID", "").strip()
    if old_vid and old_vid != vid:
        try:
            yt.videos().delete(id=old_vid).execute()
            logger.info("Deleted previous draft/card-only video: %s", old_vid)
        except Exception as de:
            logger.warning("Could not delete old video %s: %s", old_vid, str(de)[:120])

    try:
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb_png), mimetype="image/png")).execute()
        logger.info("Uploaded custom 1280x720 thumbnail to %s", vid)
    except Exception as te:
        logger.warning("Thumbnail upload skipped (non-fatal): %s", str(te)[:160])

    try:
        yt.commentThreads().insert(
            part="snippet",
            body={"snippet": {"videoId": vid, "topLevelComment": {"snippet": {"textOriginal": spec["pinned_comment"]}}}},
        ).execute()
        logger.info("Posted first discussion comment on %s", vid)
    except Exception as ce:
        logger.warning("Comment skipped (non-fatal): %s", str(ce)[:160])


if __name__ == "__main__":
    main()
