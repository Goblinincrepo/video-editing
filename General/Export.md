# Export and delivery

Use the approved brief for each video. The settings below reproduce the [PoE2 HQ workflow](../Examples/PoE2-1.0.1/Handoff.md).

## 1. Prepare footage

- In Get_Gameplay_HQ.bat, check for “1920x1080 only”. Select 1 for main clips, 2 for extra demonstrations or 3 for a single source. Check failed_HQ.txt for missing clips.
- Verify resolution and frame rate with MediaInfo or ffprobe. Scrub the first seconds of each clip because stream copies can start at a nearby keyframe.
- Use original camera, gameplay and sponsor assets. Avoid upscaling, artificial sharpening and recompressing a previous render. Stream copy preserves source quality during extraction. Compositing the final video requires encoding.

## 2. Set up the timeline

| Setting | HQ reference |
| --- | --- |
| Frame size and rate | 1920 × 1080, progressive, constant 60 fps |
| Motion | Preserve 60 fps gameplay. Repeat frames for 24/30 fps sources. Disable optical flow and frame blending. |
| Output | MP4 with H.264 video |
| Gameplay target | 17 Mbps |
| Camera and sponsor target | 10 Mbps when encoding sections separately |
| Single-pass timeline alternative | Use 17 Mbps as a starting target for the whole edit. Inspect dense combat before delivery. |
| Audio | Preserve narration and sponsor audio. Mute source gameplay. No background music. |

For a new audio encode, AAC stereo at 48 kHz and 320 kbps is a suggested starting point. Keep an approved compatible mix intact whenever possible.

## 3. Review a short test

Render a busy fight with facecam, credits and grouped tooltips. Watch at normal speed and inspect fine text at 100% size. Check for blocky effects, stutter, clipped labels and obstructed combat. Listen across a dialogue cut and both edges of the sponsor insert.

## 4. Verify the final MP4

- [ ] Confirm 1080p60 and H.264. Compare audio and video durations. Check lip sync at the beginning, middle and end.
- [ ] Watch creator changes, split camera joins, sponsor cues, reminder and sign-off. Check for duplicate dialogue and unexpected audio.
- [ ] Regenerate chapters after the last timing edit. Start at 00:00. Verify each timestamp against the rendered file and match creator names to source links.
- [ ] Run both checks below from the output folder, substituting the actual filename. Investigate any decode errors before delivery.

```powershell
ffprobe -v error -show_entries stream=codec_name,width,height,avg_frame_rate,duration,bit_rate,sample_rate,channels:format=duration,size,bit_rate -of json "Final.mp4"
ffmpeg -v error -xerror -i "Final.mp4" -map 0:v:0 -map 0:a:0 -f null -
```

## 5. Deliver

Send the verified master, chapter list and source credits. If a file limit requires splitting, provide numbered parts and a joiner. Reassemble without re-encoding and compare SHA-256 hashes of the original and reassembled MP4 with Get-FileHash. Keep footage, renders and delivery parts outside Git.
