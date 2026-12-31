# Private editing worker

For new scripted projects use [section recording](../../General/Narration.md). The existing example exercises the older separate host camera workflow.

Experimental. Use Python 3.11+ and FFmpeg with ffprobe, libx264 and AAC on an approved CPU worker. No cloud account, automatic uploads, provisioning or GPU access are required. Run from the repository root. Keep project files outside the checkout. Use one writer per project and immutable originals. Allow disk space for lossless intermediate files.

Copy [example.json](example.json) to a private project folder as project.json and replace its examples. The four-second fixture illustrates timing only. Record the actual Git commit and current status. Source paths resolve relative to project.json. Use trusted project files and local paths.

~~~sh
python Tools/Editor/edit.py /private/project.json status
python Tools/Editor/edit.py /private/project.json index game --worker
python Tools/Editor/edit.py /private/project.json find game --worker
python Tools/Editor/edit.py /private/project.json proxy game --worker
python Tools/Editor/edit.py /private/project.json pauses host --worker
python Tools/Editor/edit.py /private/project.json speech host --model /models/whisper --worker
python Tools/Editor/edit.py /private/project.json words host --model /models/whisper --start 20 --worker
python Tools/Editor/review.py /private/project.json full --worker
~~~

## Review workflow

Use the [review worker](Review.md) for new edits. It handles parallel preparation, selected cuts, full reviews and approval checks. The older edit.py render entry point is for compatibility and lacks the review approval gate.

- Start with empty cuts to inventory media. Status hashes all sources and writes .edit/latest.json and versioned project and handoff files. Save a status snapshot before editing. Restore a prior project by copying its project JSON beside the originals under a fresh name. Render receipts link revisions to master filenames. Keep review decisions in status and source attribution in assets.
- On Windows use `--model "$HOME/AppData/Local/GoblinStudio/Speech" --worker` in PowerShell to run the installed Studio engine locally on CPU. Set `$env:EDIT_VOCABULARY` to a short list of names for this job if useful. Clear it after the job. Changes invalidate the speech cache. Timings are estimates. Verify terms, numbers and cuts against the recording.
- Other model folders require optional faster-whisper and a compatible preinstalled model. No download is attempted. Alternatively supply a transcript file with source_sha256 from the handoff and words as an array of objects with word, start and end in source seconds. Omit --model for import. The words command retrieves up to 100 words starting within 20 seconds. Pauses outputs candidate silence ranges. Review all dialogue cuts by ear.
- Index samples twice per second and records five-second motion scores and possible scene changes. Find prints up to five windows outside selected primary footage. Use original footage for decisions. Proxy keeps audio when present for review and is excluded from master inputs inside .edit.
- Every cut selects video and audio IDs. Set in and audio_in in source seconds. Audio defaults to the same offset. Use positive integer frames at 60 or 30 fps. Trim camera and audio to the same original time. Use unique IDs, creator on gameplay, sponsor flag for inserts, and reuse_reason for intentional overlapping video ranges. Chapter entries are draft start points.
- Layers composite in array order. A box is [left, top, width] in output pixels. Span is [first frame, exclusive end] relative to the cut. Use transparent PNGs for approved graphics, or video for facecam. Set layer in independently. Templates supply default fields. Use role tooltip, verified true, source, approved_sha256 and matching project and asset patch for reviewed tooltip cards.
- Render uses the cuts as supplied. It adds no automatic fades, layout design, dialogue edits or music. Supply finished graphics and review hard cuts. Use a conventional editor for unsupported transitions or effects. This workflow expects synchronized SDR sources with aligned stream starts. Check HDR, variable frame rate, rotation and split recordings before use.
- Only changed compositions are rebuilt. A changed timeline still requires a final encode from lossless parts. A repeated identical master uses its checked cache. The worker validates new masters by full decode, frame count, size, codecs, rate and audio duration. Follow [export](../../General/Export.md) for visual review, chapters and delivery. Use a new cache version when media processing changes. Archive old revisions before clearing any cache.

## Regression checks

Run python Tools/Editor/test_edit.py -v on the worker. Tests generate disposable CPU fixtures. Set EDIT_MODEL and EDIT_SPEECH to a model folder and a short known speech recording for the optional live transcription check. Confirm its wording and timing separately. See the [production pilot](../../General/Efficiency.md) before using this branch for delivery.
