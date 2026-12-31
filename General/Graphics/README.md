# Goblin Inc channel graphics

Use this kit to carry the channel identity into a fresh edit. Start from the [spoken cues](../Visual-Planning.md). Keep project plans, recording paths, images and generated media local. Reuse the renderer, artwork and fonts at **one repository revision**. Never substitute the Studio icon, a traced logo, a similar system typeface or an old chapter effect.

## Quick start

Keep [kit.json](kit.json) and its nine files in their relative locations under `General/`. Compare the manifest to the live pinned revision before using a cached copy. Verification checks SHA-256 with LF line endings for scripts and license files. Restore any mismatched file from that same revision. The [chapter renderer](../Chapter-Intros/intros.py) is a sibling dependency.

Use Python 3.10+, Pillow 10+, NumPy and, for movie export, FFmpeg with qtrle. From the directory containing `General`, with your project files in a separate working directory, run the commands below. Use a new output folder each time.

```sh
python -B General/Graphics/channel.py verify
python -B General/Graphics/channel.py check ../work/plan.json --height 720
python -B General/Graphics/channel.py sample ../work/plan.json --frame 650 --height 720 --out ../work/cue.png
python -B General/Graphics/channel.py render ../work/plan.json --height 1080 --out ../work/final-art
```

The CLI defaults to 720 for review. Rebuild from source images at 1080 for delivery. Supply `--ffmpeg` if needed. For an existing Python compositor, import [channel.py](channel.py), create `Film(plan_path, height=1080)`, call `inspect()` and composite its `frame(n)` as straight-alpha RGBA at the absolute output frame. Add the chapter cues to the mix separately.

## A runnable timing example

Save as UTF-8 JSON. This stripped-down example needs no screenshots. Replace all copy, timings and navigation from the new recording.

```json
{
  "fps": 60,
  "frames": 2400,
  "transition": {"preset":"01","trigger":"new question"},
  "chapters": [[0,"Opening"],[610,"Which setup fits?"],[1380,"How it works"]],
  "assets": {},
  "beats": [
    {"frame":610,"cue":"which setup fits","chapter":true,"change":"new question","read":650},
    {"frame":850,"cue":"the first setup","version":"Rapid","change":"another option","read":880},
    {"frame":1380,"cue":"how it works","chapter":true}
  ],
  "cuts": [626],
  "events": [
    {"kind":"open","in":0,"out":150},
    {"kind":"chapter","in":610,"out":830,"lines":["WHICH SETUP","FITS YOUR GEAR?"]},
    {"kind":"label","in":850,"out":1120,"lines":["RAPID","VERSION"]},
    {"kind":"close","in":2265,"out":2400}
  ]
}
```

For a new video with chapter graphics, set one `transition` on the plan. Choose a [preset](../Chapter-Intros/README.md) and a `trigger` that names the kind of change it marks. Classify each decision point with `change` before scheduling graphics. The checker requires a single title for every matching cue and rejects extra titles, mixed presets and titles covering other classified changes. Match the trigger text exactly. Check for missing or misclassified cues against the narration. Use the same rule in every section of a split render.

All frame numbers are zero-based output frames, inclusive in and exclusive out. Use whole 30 or 60 fps. Record actual spoken **beats before events**. Start the first named chapter at zero. Add a viewer chapter for each subject worth revisiting, including relevant subtopics within one recording. Put actual incoming picture cuts in `cuts`.

| Beat field | Meaning |
| --- | --- |
| `frame`, `cue` | Required anchor and short spoken phrase. Add `read` for a settled check up to one second after the anchor. Otherwise checks run on the anchor. |
| `show` | List of asset IDs that must be readable together. For live footage, log the verified shot in the edit sheet. |
| `pair` | Two card IDs in expected left-to-right order for this comparison. Repeat on each distinct spoken pair. |
| `version` | Exact first line when an additional orientation label is needed. Omit if the image identifies the setup. |
| `chapter` | True requires a navigation point within one second of the anchor. |
| `change` | Use the video’s trigger for matching changes. Give other changes a different name. Leave ordinary commentary unclassified. |
| `major` | Older plans use true to require a title or false to keep a cue clear. With a video rule prefer `change`. |
| `image_only` | Set true when the panel or live UI already communicates the point. The checker flags captions and chapter graphics during this cue. Native highlights and credits remain available. The editor identifies these beats by inspecting the shot. |
| `until` | Optional exclusive end frame for the above restrictions, from `frame` through at least `read`. Defaults to one frame after `read`. |
| `exception` | A specific reason a visual expectation cannot apply. Generates a review warning. Navigation is checked independently. |

Keep a map of `assets` from unique IDs to original file paths relative to the plan or absolute. Give every unused ID a reason in `unused`. Use exact source images. For a hook preview, a beat like `{"frame":260,"read":280,"cue":"two different rolls","pair":["rollA","rollB"]}` can check two events like these.

```json
[
  {"kind":"card","in":250,"out":370,"asset":"rollA","at":[298,382],"fit":[422,488]},
  {"kind":"card","in":250,"out":370,"asset":"rollB","at":[982,382],"fit":[422,488]}
]
```

## Automatic emphasis

For new edits supply `speech` in the private plan. The same [local pass](emphasis.py) runs during check, sample and export. It reads no game or format ID. Plans without speech retain their existing events.

- **From the editor.** Set `speech.handoff` to the approved handoff JSON and `speech.transcripts` to a map of narration asset IDs to the corresponding editor speech JSON paths. The pass checks the source hashes, tracks, duration and frame rate, maps word midpoints through retained audio ranges, and protects demonstrations and unmapped tracks. Map only the intended narration. Paths are relative to the graphics plan.
- **Already aligned.** Alternatively supply `speech.words` as ordered objects with `word`, `start` and `end` in output seconds. Preserve transcript punctuation. Do not pass raw source seconds after cutting. Optional `speech.mic` points to an aligned 16-bit PCM WAV for relative word energy.
- **Visual evidence.** Pass inspected text or OCR windows as `speech.visible` entries with `in`, `out` (exclusive frames), and `text` or `busy: true`. Existing artwork, protected image-only beats and busy ranges take priority. The pass doesn't inspect pixels or infer paraphrases. Keep presenter and credits clear in the composite.
- **Word color.** In a narrated plan, give each emphasis phrase one gold keyword against ivory. A phrase that wraps still has one keyword. Give each equal list item its own keyword. The detector considers negation, quantities, result words, vocal stress and content words. Inspect the choice in the private report. Color never changes which phrases appear, word size, spacing or cues.
- **Overrides.** The `focus` array has one zero-based word index per line. Use `null` on a line without an accent. For example, `["AT LEAST FIVE","WORKING DAYS"]` uses `[2,null]`. On explicit emphasis in a narrated plan set `peers: true` for one automatic focus per line. Project `accents` can assign a hex color to the focused word or a whole category label. Full-line mappings take precedence. Use `at` to change placement.

The detector groups short parallel phrases using punctuation, pauses, framing and recurrence. It checks relative mic level and short complete warnings or exclamations for delivery. It also extracts short decisions, warnings, requirements, definitions, contrasts, consequences and bounded quantities from the transcript. It keeps exact word spans and their timestamps. A line break gives the next line its own spoken cue. Conditions, uncertain boundaries and long claims can require review. Inspect the full sentence in the report before shortening a claim. Questions are skipped.

The report lists recurring two- to four-word phrases separately. The count is the number of distinct sentence occurrences. A repeated name alone stays off screen. Check whether the visual already explains it and whether an important claim about it deserves emphasis.

These English heuristics are separate from the editorial information score. At 5 points a group can render automatically if it fits and has sufficient reading time. At 3–4 review it. Lower scores, duplicates and conflicts stay out. The check prints decisions. Export adds a private `emphasis.json` with signals and reasons. Inspect the surrounding speech and shot, especially when punctuation is unreliable. To override, supply the preferred event or protect the interval. Explicit events take precedence.

## Compose the frame

Use a 1280 × 720 design grid. Dimensions scale with the output. Events draw in list order, with higher optional `layer` values on top. Set `dim` to false on a treatment to omit its underlying soft shade. Keep the HUD and existing evidence visible. Review at playback speed. Fit the **real content** of each card, including any line you intend to enlarge.

| Event kind | Controls |
| --- | --- |
| `open`, `close` | Use one 2.5 s reveal starting at zero. Finish on a clean tail with about 2.25 s for the resolve, minimum 1.5 s. For a different approved opening, ending or a partial edit, record the specific reason under `exceptions.open` or `exceptions.close`. |
| `chapter` | Inherit the video's preset. Use two `lines` for 01 or 02 and three for 05. Existing plans without a video rule retain consistent event-level IDs, with 01 as the fallback for an omitted ID. Opening, closing and chapter graphics need exclusive space. Optional `hold` is the total reading hold in 60 fps frames. At 30 fps round total length up and incoming offsets to nearest, halves up. Check reports the required duration and incoming frame. |
| `card` | `asset` ID and center `at`. For explanation pairs try [254,396] and [1026,396]. Default max `fit` is [375,530]. Optional `crop` is [left,top,right,bottom] in original image pixels. Preserve aspect ratio. Leave room for entry and 14 px of peak-to-peak travel over four seconds at 720p. Motion scales with output and settles for `hits`. |
| `board` | Fit the entire `asset` with context intact. Verify the panel itself was captured in full. |
| `hits` on card or board | List of [in,out,left,top,right,bottom] with absolute output frames and uncropped source coordinates. Show a clean hold first. Lift the native card line or sweep full board rows. Give grouped rows the same window. |
| `spot` | Highlight a live UI state using `box` as [left,top,width,height] in the design grid. |
| `label`, `note` | Two `lines` for orientation or condition and consequence. Use a smaller gold setup above the ivory takeaway. |
| `emphasis` | One to three short `lines`, with one absolute frame in `cues` for each spoken onset. Keep the same size, hold after the last word and clear together. |
| `choice` | Two equally important terms as separate `lines`. Shared fit and simultaneous reveal. Put the smaller connector in `join` (VS by default, OR, AND or +). |
| `steps` | Two or three short unnumbered actions in order. The renderer adds numbers and matches text size for a recap. Time separate one-line cues to actual demonstrations. |
| `verdict` | Two `lines` for the deciding condition and the speaker’s recommendation. Reveal separately after the comparison. |
| `metric`, `single` | Three lines for condition, number and units or consequence. One line for a short standalone statement. |
| `guest`, `credit` | Use `name` for the central introduction, then a one-entry `lines` array for the persistent credit. Retain exact spelling. Move the credit below any continuing header. |

Choose placement for each shot. Repeated implicit label, note or comparison positions trigger a review warning. Set `at` explicitly when the same space still works. Text events accept optional `width` and `at` for the first line’s vertical center. Use the left edge for label, note and credit, horizontal center otherwise. Shorten overlong copy. Where a format requires custom elements, preserve its explicit rules and test against the kit.

## Pick a text role

Follow the [decision table](../Editing.md#text-hierarchy). This example puts two equal alternatives in the gap between their panels.

```json
{"kind":"choice","lines":["EXTRA CHARGES","CDR ON HIT"],"join":"VS","at":[640,256],"width":331,"in":420,"out":720}
```

Legacy `compare` still renders its original unequal layout with a review warning. Select `choice`, `note` or `verdict` for new work. Checks can flag obvious connectors in unequal layouts. Confirm the meaning with the voice before accepting or changing a layout.

## Use the render

Read `placement.json`. Composite each MOV over the original shot for its stated range with straight alpha. End the overlay at its out frame, with no repeated last frame. Cut the underlying picture at each listed `cuts` frame. Place each stereo WAV at `start_sample` in the 48 kHz timeline. This includes the 50 ms lead for 01 and 05. Cold Cut is silent. Keep voice continuous. The renderer produces overlays and cues only. Build and verify chapters in the actual master.

Run the [editorial checks](../Editorial-QC.md) even on a clean plan. The tests in [test_channel.py](test_channel.py) use synthetic local data. Run `python -B General/Graphics/test_channel.py` after component changes. Update the manifest when changing a kit file.

## Assets

[Gold-Goblin.png](Gold-Goblin.png) is the channel mark also used in The Relay. The bundled [Anton](Fonts/anton-OFL.txt), [Barlow and Barlow Condensed](Fonts/barlow-OFL.txt) files retain their SIL Open Font License notices. Font files match [Google Fonts at the recorded revision](https://github.com/google/fonts/tree/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl). Anton Regular is named Anton.ttf here.
