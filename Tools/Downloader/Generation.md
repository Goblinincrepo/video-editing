# Create a project download package

Use the approved footage list and [edit sheet](../../General/Edit-Sheet.md). Keep project-specific lists, logs and media outside the shared repo.

## Required source metadata and naming

- Record the credited creator, class (or equivalent character category), build name and original source URL for every source. For build-related footage, if the build name is missing, ask the user for it before finalizing the download package. Consolidate missing names into one short question. Never guess or label a build Unspecified, Unknown or TBD in a final package. Reuse names already supplied by the user.
- Name all footage `CreatorName_Class_Build_part001.mp4`, incrementing the three-digit part number for each additional file for that creator/class/build. Use underscores between words, preserve recognizable creator spelling, and sanitize unsafe Windows filename characters. For non-build footage use the applicable subject in place of class/build. Avoid collisions across sources; use fresh stems when source or selection changes.
- Normalize YouTube URLs to the actual 11-character video ID; remove tracking, playlist and timestamp parameters. Preserve original source links and source-relative time offsets for credits and editing.

## Choose the workflow automatically

1. If actual video frames can be inspected, identify continuous gameplay intervals, excluding intros, menus, build explanations and outros unless requested. Generate a timestamp-based package with the repository launcher/helper. Never invent clip times.
2. If actual video frames cannot be inspected, automatically generate a review-footage package instead. Download the supplied sources and partition the full footage into upload-ready files without asking the user to inspect videos, select intervals or enter timestamps. Clearly label these as review footage, not verified gameplay. Once uploaded, the assistant identifies gameplay and supplies source-relative edit selections.
3. The user's only routine steps should be extracting the package, running the batch file and uploading the resulting footage. Asking for missing build names is required metadata collection, not footage inspection.

## Timestamp-based package

- Reuse Get_Gameplay_HQ.bat and Download.ps1. Generate a new Sources.csv using [Sources_Template.csv](Sources_Template.csv), one row per continuous selection, comma-separated UTF-8 with appropriate CSV quoting.
- Use Main for planned footage and Extra for alternates. Enter the credited creator. Use clean YouTube video URLs.
- Use HH:MM:SS for Start and End, with leading zeros; verify End follows Start and is within the source duration. Finished-edit timeline positions are separate.
- Use the naming convention above for Filename without extension. The helper accepts unique ASCII stems of 1–96 characters, beginning with a letter or digit.
- Deliver Sources.csv, Get_Gameplay_HQ.bat, Download.ps1 and README.md together. Explicitly use FFmpeg section extraction and verify duration, resolution, audio and size. Do not fall back to full videos in this mode; switch explicitly to review mode if inspection is unavailable.

## Automatic review package

- Deliver a ready-to-run Windows batch launcher, helper, source manifest and README together. No manual timestamp entry. Include every approved source.
- Prefer native video up to 1080p and native frame rate, MP4/H.264 for review compatibility, no audio. Do not upscale.
- Default to approximately four-minute parts; shorten or re-encode as needed. Every delivered MP4 must be no more than 500,000,000 bytes (500 decimal MB), safely below the 512 MB chat limit. Check actual bytes, not estimated size. Apply the same ceiling to timestamp-based clips.
- Verify playable video, duration, no audio and complete contiguous coverage of the source in review mode, with source-relative offsets recorded in a manifest. Never silently omit a failed part. Keep the temporary full source separate from upload-ready files and delete it only after all parts pass verification. Report failures and allow retry.
- Test one source before processing the entire list when the environment permits; disclose any untested execution. Do not claim successful downloads or verified gameplay without evidence.

These rules apply to every game and video type.
