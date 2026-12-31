# Review worker

Keep the private project and media outside Git. Use the existing project schema, a 1920 × 1080 design canvas and integer 30 or 60 fps. Set title to the exact Goblin Studio project name. Mark any compressed stand-in asset with `"preview": true` and a benchmark project with `"review_only": true`. The worker cannot identify unmarked copies. Confirm originals before final approval.

## Commands

Run from the repository root on an approved worker. Use one invocation at a time per project. Each command prints its private report path, any output path, a revision and flags.

~~~sh
python Tools/Editor/review.py /private/project.json prepare --worker --jobs 2
python Tools/Editor/review.py /private/project.json quick --cut intro --worker --jobs 2
python Tools/Editor/review.py /private/project.json full --worker --jobs 2
python Tools/Editor/review.py /private/project.json final --worker --approved APPROVED_FULL_REVISION
~~~

- Prepare can run in the background while the presenter reviews the script. It warms 720p compositions without assembling a movie. Skip this if only one cut needs review.
- Quick returns the named cut and up to one whole neighboring cut on each side. Add startFrame to local frame numbers for timeline notes. For a new treatment, first choose cuts covering about 30–45 seconds of representative footage.
- Full renders the whole 720p timeline. Resolve warnings, perform the [editorial checks](../../General/Editing.md#review-and-export) and obtain approval before supplying its revision to final. The hash binds the manifest, source contents and worker version. Keep subsequent feedback outside the manifest unless changing the edit.
- Final recreates 1080p compositions from originals. A missing full report, changed revision or marked proxy blocks delivery. Run the [final checklist](../../General/Export.md#4-verify-the-final-mp4) before upload.
- CPU is the default. Jobs range from 1 to 3 concurrent compositions. Assembly and checks remain sequential. Only after explicit GPU authorization and a representative comparison, use --allow-nvenc for review encoding. Failure retries on CPU. Decoding and effects stay on CPU.
- For immutable sources only, --fast-index on prepare or quick reuses source hashes when file identity, size and timestamps agree. Omit it if files may have been replaced in place. Full and final always rehash. Cached outputs still get checksum verification. Budget storage for lossless parts. Archive needed receipts before clearing the cache.

## Components

Use prepared PNGs or video, with in and out frames relative to the cut. Built-in placements cover intro, chapter, item, comparison, leaderboard, multiplier, warning, build, interaction and sponsor_transition. The last is for the adjacent cut only. Never place layers over a sponsor insert. Override box per project template or layer. Positions scale with the output. Prepare approved type, icons and artwork separately. Text metadata controls timing and does not draw letters.

~~~json
{"template":"chapter","asset":"approved_card","text":"How the build works","start":12,"enter":10,"exit":8}
~~~

At 60 fps this yields span [12,156), including 126 settled frames. An explicit span wins. Set wpm per project if needed. Check the entire group at normal speed. For longer comparisons allow extra time manually. Fades use frame counts and the fully settled hold excludes both fades. For supplied animated graphics leave fades at zero if already baked in.

## Review reports

Use focus true for a focal graphic without text. Use highlight_of with the base asset ID, repeats_visible for known duplicates and zoom for the planned enlargement ratio. They annotate the edit. Warnings flag competing focal points, four changes within five seconds, delays under 0.4 seconds, highlights beyond the image, zoom above 1.2× and short holds. They cannot infer screen contents. Review visually before changing the cut.

New encodes undergo a full decode, frame count, dimensions, codec, frame rate and audio duration checks. Scan results include near-black frames, possible freezes, long quiet sections and full-scale peaks. Timestamps are relative to the output. Static cards and deliberate pauses can trigger flags. Check audio sync, actual clipping, transitions, lingering graphics and clarity by watching and listening.

In the companion Studio branch open Review → Production and import the private .edit/review-*.json reports. Keep notes with their revision, time, cut and scope. Project notes stay private. Promote approved component changes to the corresponding template and channel changes to the shared guide once. Keep private filenames, timestamps and footage out of shared rules.

Run `python -m unittest discover -s Tools/Editor -v` for both test suites.
