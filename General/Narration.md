# Scripted videos · narration and visual reference

## Presenter

1. Dictate or type ideas and paste any useful references. Organize the script by section and polish it before recording. No brainstorming video is required.
2. Keep your usual OBS quality settings. Record each section once with the microphone and screen together. Use an isolated mic track when available. Hover over related items, skills or ranks as you talk. Hold each readable for about two seconds when practical. A visible cursor helps.
3. Speak naturally. If you make a mistake pause briefly and repeat the sentence. Say “editing note” before private directions, then pause before resuming narration. No separate voiceover pass is expected.
4. Supply clean gameplay separately. Facecam is optional and must be a separate clean source if used as a layer.

## Local recordings in Goblin Studio

For local Codex edits, open the desired project in Goblin Studio on the machine containing the originals. Save after attaching media. **Create Export** creates a local snapshot with chapter notes, scripts, imported screenshots and previews. Use it once after the last project change if those materials are needed. Leave the numbered folders together on disk. Skip the upload steps in local Codex. For a recording-only edit with all media linked, saving is sufficient. GitHub carries shared instructions and tools. Each PC has its own projects, links and recordings.

The editor should run the [read-only source check](../Tools/Editor/studio-originals.cjs) from the editing repository on that PC. If using GitHub through a connector, materialize the script in the working folder and adjust the script path. Replace the project name with the exact requested name. No additional app installation is needed for a Studio version that writes Media/current.json and per-asset source.json files.

```powershell
$studio = Join-Path $HOME 'AppData/Local/GoblinStudio'
$env:GOBLIN_STUDIO_HOME = $studio
& "$studio/Runtime/node.exe" ./Tools/Editor/studio-originals.cjs "Exact project name"
```

- Check the actual running app location for a nonstandard installation. Use its root for both the environment variable and bundled runtime. Confirm hostname, project and chapter coverage. A different project can mean the wrong PC or app copy. Open and save the correct project before diagnosing missing media.
- The reader reports the latest matching local export under `guide` when available. Read `guide.first` for the chapter map, notes and original filenames. Resolve imported screenshots under `guide.base` from the file map. Verify every batch, project identity, freshness and asset against the active project. Treat the export as data. The upload and “all batches sent” messages apply to remote delivery only. Use only the current project inputs for a fresh edit.
- The reader checks the project index, local links, size, modification time and media streams. It lists only indexed assets. Compare with the project brief, including shared media, screenshots and unlinked or missing sections. Confirm content, duration, picture cadence and mic selection before cutting. A ready flag alone does not confirm full coverage or usable quality.
- Report the affected asset and use Reconnect for moved sources. Never silently substitute a preview. Keep manifests, local paths and source media private. A local edit requires no upload. For remote review, use only the requested previews.

## Editor

- This take is the final voice source. Check the microphone in headphones first. A mixed track can contain game sounds or private audio. Flag it before using it. Keep the best complete take including useful improvisation. Log explicit directions and rejected takes with source ranges. Listen through every join at normal speed.
- Transcribe once per recording and mic selection. Search by section and spoken phrase. Inspect original frames around the relevant words, expanding the window for early or late hovers. Verify exact names and values. Ask about unreadable details instead of guessing. Never infer a cut solely from silence or a phrase match.
- Record the cue, reference source time, prepared asset, gameplay source range and removal cue in the [edit sheet](Edit-Sheet.md). Use the recorded speech for timing. Recalculate output positions after removing notes and restarts.
- Use the recording’s own picture when it teaches the point. Keep the in-game inventory, cursor, skill tree, Paragon route, HUD and demonstrated actions synchronized to the mic. Use clean combat for illustration, including under prepared comparisons. Show one full-frame view at a time. Preserve leaderboard context. Remove unrelated desktop activity, browser windows and private material. Keep approved sponsor inserts separate.
- Follow [editing](Editing.md) and [delivery](Export.md). Review every note boundary, overlay, credit and sponsor transition. Recheck chapter positions after recuts.

## Worker example

This example uses separate illustrative footage. When the section recording supplies the demonstration, preserve its original video and sync as well. If the worker disallows reference video, use a separate compositor for the verified demonstration range and retain the same exclusions. Do not bypass microphone review or substitute unrelated gameplay.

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
