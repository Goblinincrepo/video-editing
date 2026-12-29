# Export and delivery

Use the approved delivery settings for this video. If the brief leaves settings open, use the defaults below for mixed-rate gameplay edits.

## 1. Prepare footage

- Follow the [downloader setup](../Tools/Downloader/README.md). In Get_Gameplay_HQ.bat, check for “1920x1080 only”. Select 1 for main clips, 2 for extra demonstrations or 3 for a single source. Check failed_HQ.txt for missing clips.
- Verify resolution and frame rate with MediaInfo or ffprobe. Scrub the first seconds of each clip because stream copies can start at a nearby keyframe.
- Use original camera, gameplay and sponsor assets. Avoid upscaling, artificial sharpening and recompressing a previous render. Stream copy preserves source quality during extraction. Compositing the final video requires encoding.

## 2. Set up the timeline

| Setting | Channel default |
| --- | --- |
| Frame size and rate | 1920 × 1080, progressive, constant 60 fps |
| Motion | Preserve 60 fps gameplay. Repeat frames for 24/30 fps sources. Disable optical flow and frame blending. |
| Output | MP4 with H.264 video |
| Gameplay target | 17 Mbps |
| Camera and sponsor target | 10 Mbps when encoding sections separately |
| Single-pass timeline alternative | Use 17 Mbps as a starting target for the whole edit. Inspect dense combat before delivery. |
| Audio | Preserve narration and sponsor audio. Mute source gameplay. No background music. |

### YouTube SDR reference

[YouTube’s upload guidance](https://support.google.com/youtube/answer/1722171?hl=en) recommends 8 Mbps for 1080p at 24–30 fps and 12 Mbps at 48–60 fps. The 17 Mbps gameplay target above is a channel choice for busy combat. For an entirely 30 fps recording, keep 30 fps unless the brief calls for another rate. Reserve the mixed-rate 60 fps workflow for edits that benefit from real high-frame-rate footage.

For SDR use BT.709, progressive H.264 High Profile, 4:2:0 and variable bitrate. Enable Fast Start for MP4 when available. Check that footage has been converted correctly before changing color tags. For a new stereo mix use AAC-LC at 48 kHz, targeting 384 kbps where supported. Preserve an approved compatible mix without another lossy encode.

## 3. Review a short test

Render a busy fight with facecam, credits and grouped tooltips. Watch at normal speed and inspect fine text at 100% size. Check for blocky effects, stutter, clipped labels and obstructed combat. Listen across a dialogue cut and both edges of the sponsor insert.

## 4. Verify the final MP4

- [ ] Confirm 1080p60 and H.264. Compare audio and video durations. Check lip sync at the beginning, middle and end.
- [ ] Watch creator changes, split camera joins, sponsor cues, reminder and sign-off. Check for duplicate dialogue and unexpected audio.
- [ ] Regenerate chapters after the last timing edit. Start at 00:00. Verify each timestamp against the rendered file and match creator names to source links.
- [ ] Run both checks below from the output folder, substituting the actual filename. Investigate any decode errors before delivery.

```powershell
ffprobe -v error -show_entries stream=codec_name,width,height,avg_frame_rate,duration,bit_rate,sample_rate,channels,pix_fmt,color_space,color_transfer,color_primaries:format=duration,size,bit_rate -of json "Final.mp4"
ffmpeg -v error -xerror -i "Final.mp4" -map 0:v:0 -map 0:a:0 -f null -
```

### Chapter check

For [manual YouTube chapters](https://support.google.com/youtube/answer/9884579?hl=en), start at 00:00, supply at least three titled entries in increasing order and allow at least 10 seconds per chapter. Check the last start against the full runtime. If a reminder is too short, keep it in the edit and combine its chapter with the closing section.

## 5. Deliver

Send the verified master, chapter list and source credits. If a file limit requires splitting, provide numbered parts and a joiner. Reassemble without re-encoding and compare SHA-256 hashes of the original and reassembled MP4 with Get-FileHash. Keep footage, renders and delivery parts outside Git.
