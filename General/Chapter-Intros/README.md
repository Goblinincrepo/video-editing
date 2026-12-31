# Goblin Inc chapter transitions

Use **01 The Relay** for every chapter transition in new videos. Keep the [channel opening](../Editing.md#goblin-inc-guide-style) separate. Use simple cuts within a topic.

![The Relay](01-The-Relay.svg)

The gold goblin moves left and reveals a vertical gold rule and two lines in Barlow Condensed ExtraBold Italic. Set the first line in ivory and the final line in gold. Preserve the brush and tap under the voice. Open the SVG in a browser to see the motion. [intros.py](intros.py) contains the production design.

## Timing

The example reads “WHICH SETUP FITS YOUR GEAR?” All frame counts use 60 fps. Frame 0 starts the graphic. Cut to the incoming full-frame shot at the frame indicated. Keep narration continuous.

| Preset | Enter | Read | Exit | Total | Incoming shot |
| --- | ---: | ---: | ---: | ---: | ---: |
| 01 The Relay | 30 | 171 | 19 | 220 · 3.67 s | 16 |

Write the title for the new spoken topic. Keep the emphasis on the last line. Shorten copy if the lettering gets small at phone size. The renderer extends the [reading hold](../Editing.md#transitions) for longer titles. Add 18–30 more frames for unfamiliar terms with `--hold` set to the **total** desired reading frames. Clear the title on exit and keep the gameplay at its original framing.

## Render an overlay

Use the [verified channel kit](../Graphics/README.md) for a complete timeline. These standalone commands use the same packaged fonts and mark. Use Python 3.10+ with Pillow and NumPy. Preserve the chosen preset and its sound design. The old vertical strip is retired.

From this folder, use a fresh output directory outside the checkout for each run. Replace the sample paths with your local paths.

```sh
python intros.py 01 --fonts ../Graphics/Fonts --logo ../Graphics/Gold-Goblin.png --height 720 --out ../../../render-01
```

Omit `--lines` for the example or supply each line in quotes, e.g. `--lines "WHICH STATS" "MATTER MOST?"` for a new topic. Use `--height 1080` for final delivery. Import the numbered PNG sequence at 60 fps with straight alpha. Place the supplied stereo WAV three frames before frame 0 at 60 fps and keep it below the voice. For direct compositing, call `Intro("01", fonts, logo=mark_path, height=720).frame(rgb_image, n)` with a Pillow RGB source frame and zero-based local frame number.

Existing timelines can still reproduce [02 Cold Cut](02-Cold-Cut.svg) and [05 Split Screen](05-Split-Screen.svg) by explicit ID. Preserve their original timing on revisions.

Use original video, audio and artwork for finals. Stop if required originals are missing. Keep review clips, rendered sequences and project-specific assets outside Git.
