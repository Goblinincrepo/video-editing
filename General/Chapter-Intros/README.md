# Goblin Inc standard chapter intros

Use one of these three designs for a major section change in a narrated guide. The IDs match Transition Study 02. The [channel opening](../Editing.md#goblin-inc-guide-style) plays once at the start of the video.

| 01 · The Relay | 02 · Cold Cut | 05 · Split Screen |
| --- | --- | --- |
| ![The Relay](01-The-Relay.svg) | ![Cold Cut](02-Cold-Cut.svg) | ![Split Screen](05-Split-Screen.svg) |
| The gold mark moves left and releases two lines beside a gold rule. | A short dip under centered ivory type keeps the voice moving. | The angled panel leaves the right side open for gameplay. |
| Barlow Condensed ExtraBold Italic, ivory over gold. Soft brush and tap. | Barlow SemiBold above Anton. No added sound. | Barlow Condensed ExtraBold Italic with a gold final line and a small Barlow SemiBold wordmark. Soft brush in and out. |

The loops use stand-in backgrounds. Open an SVG in a browser to see it move if your viewer shows a still. [intros.py](intros.py) contains the production motion, type, shadows and sound cues.

## Timing

The example reads “WHICH SETUP FITS YOUR GEAR?” All frame counts use 60 fps. Frame 0 starts the graphic. Cut to the incoming full-frame shot at the frame indicated. Keep narration continuous.

| Preset | Enter | Read | Exit | Total | Incoming shot |
| --- | ---: | ---: | ---: | ---: | ---: |
| 01 The Relay | 30 | 171 | 19 | 220 · 3.67 s | 16 |
| 02 Cold Cut | 14 | 168 | 13 | 195 · 3.25 s | 7 |
| 05 Split Screen | 27 | 169 | 21 | 217 · 3.62 s | 14 |

Write the title for the new spoken topic. Use two lines for 01 and 02, three for 05. Keep the emphasis on the last line. Shorten copy if the lettering gets small at phone size. The renderer extends the [reading hold](../Editing.md#transitions) for longer titles. Add 18–30 more frames for unfamiliar terms with `--hold` set to the **total** desired reading frames. Clear the title on exit and keep the gameplay at its original framing.

## Render an overlay

Use the [verified channel kit](../Graphics/README.md) for a complete timeline. These standalone commands use the same packaged fonts and mark. Use Python 3.10+ with Pillow and NumPy. Preserve the chosen preset and its sound design. The old vertical strip is retired.

From this folder, use a fresh output directory outside the checkout for each run. Replace the sample paths with your local paths.

```sh
python intros.py 01 --fonts ../Graphics/Fonts --logo ../Graphics/Gold-Goblin.png --out ../../../render-01
python intros.py 02 --fonts ../Graphics/Fonts --out ../../../render-02
python intros.py 05 --fonts ../Graphics/Fonts --out ../../../render-05
```

Omit `--lines` for the example or supply each line in quotes, e.g. `--lines "WHICH STATS" "MATTER MOST?"` for 02. Default output is 1920×1080. Use `--height 720` for review. Import the numbered PNG sequence at 60 fps with straight alpha. Place the supplied stereo WAV for 01 or 05 three frames before frame 0 at 60 fps and keep it below the voice. For direct compositing, call `Intro("02", fonts, height=1080).frame(rgb_image, n)` with a Pillow RGB source frame and zero-based local frame number.

Use original video, audio and artwork for finals. Stop if required originals are missing. Keep review clips, rendered sequences and project-specific assets outside Git.
