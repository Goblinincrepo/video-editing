# Gameplay downloader for Windows

Use only footage you have permission to download and reuse. Keep the creator and original link with the edit sheet.

1. Install [yt-dlp](https://github.com/yt-dlp/yt-dlp), [FFmpeg and ffprobe](https://ffmpeg.org/download.html) and [Deno](https://deno.com/). Make sure all four commands are on PATH. In a new terminal run `where.exe yt-dlp ffmpeg ffprobe deno`.
2. Copy this folder to the project workspace. Keep Get_Gameplay_HQ.bat and Download.ps1 together. Copy Sources_Template.csv to Sources.csv and replace both sample rows with real selections. See [Generation.md](Generation.md).
3. Double-click Get_Gameplay_HQ.bat. Choose 1 for main clips, 2 for extras, 3 for all clips from one URL or 4 for everything.
4. Check Gameplay_HQ_1080p and Extras_HQ_1080p beside the launcher. Scrub both ends of every clip. Stream copies may start near a keyframe. Use the editor for precise cuts.

The downloader requests video-only 1920 x 1080 streams, preferring higher native FPS then bitrate. It remuxes to MP4 without upscaling or re-encoding. A source without an exact match fails. Each clip must have one 1080p video stream, no audio and a duration within three seconds of the requested span.

Failures append to failed_HQ.txt. Check the console for the original error. Correct the source or times and rerun. Verified files are skipped by filename and media checks. **Use a new filename when changing a URL or time range.** The tool cannot tell whether two clips of equal length show the same scene. Move failed existing files aside before retrying.

[Editing](../../General/Editing.md) · [Export](../../General/Export.md)
