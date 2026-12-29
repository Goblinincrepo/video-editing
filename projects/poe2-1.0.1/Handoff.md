# Goblin Inc | PoE2 video handoff

I'm an ARPG YouTube creator covering Path of Exile 2 and Diablo 4. Continue from this summary. My current video is **Top 10 Endgame Builds in Path of Exile 2 | Patch 1.0.1**. It's a selection in no particular order based on damage, tankiness, speed, budget and scaling. Radiant Fire has two variants, so ten builds use eleven creators.

## Current state

- **Downloader complete.** Use the latest `Get_Gameplay_HQ.bat` with “1920x1080 only” at the top. Replace any earlier local copy that mentions 4K. It is a standalone Windows batch file. Run it from the desired parent folder. Choose 1 for the main clip selections, 2 for extras or 3 for one source. Output is in `Gameplay_HQ_1080p` or `Extras_HQ_1080p` alongside the batch file. Existing outputs are skipped. Failures go to `failed_HQ.txt`.
- The downloader uses yt-dlp, FFmpeg, ffprobe and Deno. It selects exactly 1920×1080, prioritizes native frame rate then bitrate, copies video without re-encoding, strips audio and verifies dimensions. No 720p fallback, 4K or upscaling. All 11 sources passed format selection against saved metadata. The full Windows download was not run here. A clip may begin at a nearby keyframe. Thunderous Impact's map section previously gave HTTP 403. Its Expedition clip worked and was used.
- **HQ export completed and verified.** The master is `PoE2_Endgame_HQ_1080p60.mp4`, 16:57.47, 1920×1080 at 60 fps, 16.1 Mbps average video bitrate, 61,048 frames and 15 chapters. Full decode passed. Audio and video durations match within 1 ms. The no-music audio and chapter timing are preserved. The older `PoE2_Endgame_1080p_Final.mp4` is the 30 fps version.
- **Delivery.** The 2,070,908,432-byte master exceeds the single-file limit. Download `PoE2_HQ.mp4.001` through `PoE2_HQ.mp4.004` and `Join_PoE2_HQ.bat` to the same Windows folder. Run the joiner to reconstruct the MP4 without encoding. The reassembled bytes were verified against the master. The joiner is separate from the source clip downloader.
- **Quality priority.** The old export encoded gameplay at about 3.9 Mbps and dropped 60 fps sources to 30 fps. The HQ export was rebuilt from original source clips at 1920×1080, 60 fps H.264, targeting 17 Mbps for gameplay and 10 Mbps for camera/ad sections. Preserve native motion. Repeat frames for 24/30 fps footage without inventing motion. Do not sharpen or upscale to compensate for compressed source footage. The downloader and final render are separate steps. Compositing requires a new encode.
- New chats may not inherit the previous workspace. Check saved files first. For minor review use the HQ master. For a fresh render use the original 3 camera segments, 2 War Thunder assets, 12 gameplay clips, edit timing and overlays. Request only missing assets needed for the specific task. Prior working files, if accessible, include `polish/edit.json`, `polish/` PNGs, `graphics/`, `shots/`, `upload/`, `rev/master.m4a`, `revchapters.meta`, `hqedit.py` and `hqjoin.py`.

## Editing preferences for PoE2 and Diablo 4

- Write direct, conversational explanations. Explain key mechanics without filler. I revise the script and record the voiceover before editing begins. Check the projected runtime including ads. This video's target was over eight minutes with a 90-second midroll.
- Keep my camera full screen for 2–3 seconds, then show gameplay with my facecam at bottom left. Here, start with Sandblast at 2.5 seconds and withhold the build title until its section starts.
- Favor sustained gameplay from credited YouTube sources. Keep the footage playing under the discussion. Mute source audio. **No background music.** Preserve narration and supplied sponsor audio. Put ad assets at the bracketed script cues and preserve the reminder.
- Show a centered YouTube logo and creator name when their footage starts. After it fades, keep their name with the class or ascendancy and build in the upper left. Use restrained fades. Cut clear mistakes, long pauses and restarts while preserving natural breaths and sentence rhythm. Avoid choppy microcuts, especially around 00:20–00:22.
- Use real tooltip screenshots from [PoE2DB](https://poe2db.tw/us/) for PoE2 and game-appropriate tooltips for D4. Show items, skills, supports and passives as mentioned, including implied nodes such as Ritualist ring effectiveness. Show skills granted by items alongside the item. Group related cards on the right, hold them long enough to read, avoid flashing them on and off, and keep gameplay, facecam and labels readable.
- [Editing style reference](https://www.youtube.com/watch?v=HXwp7j7LdkA). The generalized guide is called `Goblin_Inc_Video_Editing_Guide.md`. This handoff is based on the chat and project files. The guide attachment was unavailable during the final pass.

## Thumbnail direction

Use **STRONGEST ENDGAME BUILDS** in heavy condensed uppercase lettering, thin yellow border, yellow STRONGEST, purple ENDGAME and white BUILDS. Preferred examples use clean PoE2 ascendancy artwork without skill-tree nodes. Include Infiltrator, Infernalist, Acolyte of Chayula, Blood Mage and Deadeye. Two variants were made with either a centered lower title or three stacked lines on the left. Keep the character art recognizable. Avoid overly glossy AI renders or blurry enlargements. Do not use my footage for thumbnails.

## Chapters and original footage

- 00:00 Intro
- 00:45 Sandblast Master at Arms
- 02:21 War Thunder
- 03:51 Tornado Mana Stack Infernalist
- 04:56 Thunderous Impact Acolyte of Chayula
- 06:00 Doom Toads Blood Mage
- 07:06 Cyclone Gemling Legionnaire
- 08:05 Gloomswarm Autobomber Ritualist
- 09:15 Squire Minion Knight
- 10:27 Instant Snipe Gemling Legionnaire
- 11:45 Gas Arrow Infiltrator
- 12:45 Radiant Fire Autobomber - Ritualist
- 14:20 Radiant Fire Autobomber - Acolyte of Chayula
- 16:20 Closing thoughts
- 16:32 War Thunder reminder

### Creator links

- Sandblast Master at Arms — [Phylaris POE](https://www.youtube.com/watch?v=R5R1IxGf0rQ)
- Tornado Mana Stack Infernalist — [Palsteron](https://www.youtube.com/watch?v=64PzrjWURIQ)
- Thunderous Impact Acolyte of Chayula — [FGKorbyn21](https://www.youtube.com/watch?v=ls0n5pYnfqU)
- Doom Toads Blood Mage — [DEADRABB1T](https://www.youtube.com/watch?v=lKVWvpWqFlA)
- Cyclone Gemling Legionnaire — [J_Macc](https://www.youtube.com/watch?v=FnHp6WRP0AY)
- Gloomswarm Autobomber Ritualist — [Dreamcore](https://www.youtube.com/watch?v=26GL8K0pZmc)
- Squire Minion Knight — [Ruetoo](https://www.youtube.com/watch?v=syL5cxlIqXc)
- Instant Snipe Gemling Legionnaire — [ds lily](https://www.youtube.com/watch?v=qXkYVZn5eaY)
- Gas Arrow Infiltrator — [Fubgun](https://www.youtube.com/watch?v=MU7l-Sujm-8)
- Radiant Fire Ritualist — [KallTorak](https://www.youtube.com/watch?v=dmd2z8hM5Ig)
- Radiant Fire Acolyte of Chayula — [SFAM](https://www.youtube.com/watch?v=6chVJfOpSZ8)
