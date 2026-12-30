# Scripted videos · narration and visual reference

## Presenter

1. Dictate or type ideas and paste any useful references. Organize the script by section and polish it before recording. No brainstorming video is required.
2. Keep your usual OBS quality settings. Record each section once with the microphone and screen together. Use an isolated mic track when available. Hover over related items, skills or ranks as you talk. Hold each readable for about two seconds when practical. A visible cursor helps.
3. Speak naturally. If you make a mistake pause briefly and repeat the sentence. Say “editing note” before private directions, then pause before resuming narration. No separate voiceover pass is expected.
4. Supply clean gameplay separately. Facecam is optional and must be a separate clean source if used as a layer.

## Editor

- This take is the final voice source. Check the microphone in headphones first. A mixed track can contain game sounds or private audio. Flag it before using it. Keep the best complete take including useful improvisation. Log explicit directions and rejected takes with source ranges. Listen through every join at normal speed.
- Transcribe once per recording and mic selection. Search by section and spoken phrase. Inspect original frames around the relevant words, expanding the window for early or late hovers. Verify exact names and values. Ask about unreadable details instead of guessing. Never infer a cut solely from silence or a phrase match.
- Record the cue, reference source time, prepared asset, gameplay source range and removal cue in the [edit sheet](Edit-Sheet.md). Use the recorded speech for timing. Recalculate output positions after removing notes and restarts.
- Keep real gameplay behind prepared overlays. Town, inventory, browser, desktop, cursor and raw reference audio mixes stay out of the final edit. Create isolated verified assets such as grouped tooltips, cropped leaderboard rows or calculation graphics. Inspect for private information. Preserve the approved sponsor insert separately.
- Follow [editing](Editing.md) and [delivery](Export.md). Review every note boundary, overlay, credit and sponsor transition. Recheck chapter positions after recuts.

## Worker example

Keep project data private. In the [editor CLI](../Tools/Editor/README.md), classify every section recording as narration_reference. This activates the scripted safeguards. Older projects without that role retain their previous behavior. Start with empty cuts and run status to get the source hashes in .edit/latest.json. Track numbers count audio streams from zero. Choose explicitly when several exist. Verify sync and aligned stream starts before editing.

~~~json
{
  "assets": {
    "section01": {
      "role": "narration_reference", "path": "section01.mkv", "mic_track": 1,
      "reviewed_sha256": "replace after listening", "reviewed_track": 1,
      "exclude": [[4.0, 7.5]]
    },
    "fight": {"role": "gameplay", "path": "fight.mp4", "creator": "Replace with actual creator"}
  },
  "cuts": [
    {"id":"ring-a","video":"fight","in":12,"audio":"section01","audio_in":0,"frames":240,
     "cue":"this ring","reference_at":2.3,"direction":"Show verified ring tooltip"},
    {"id":"ring-b","video":"fight","in":16,"audio":"section01","audio_in":7.5,"frames":180}
  ]
}
~~~

At 60 fps the example omits 3.5 seconds of directions while gameplay continues. All times except frames are seconds. Use an empty exclude list only after reviewing the take. Imported transcripts require source_sha256 and mic_track. Audio review and visual identification are editorial tasks. The worker checks supplied exclusions and stream selection. Direction and reference_at are handoff notes. Add actual layers separately to render graphics.
