# Create a project download package

Use the approved footage list and [edit sheet](../../General/Edit-Sheet.md). Reuse the launcher and helper unchanged. Generate a new Sources.csv for each project.

## Instructions for the writer or AI

1. Confirm the creator, source link and exact start and end in the original video. Timeline positions in the finished edit are separate. Flag missing selections for review. Never invent clip times or links.
2. Copy the header in [Sources_Template.csv](Sources_Template.csv). Use one row per continuous selection. Save as comma-separated UTF-8. Quote fields containing commas and double any embedded quotation marks.
3. Use Main for planned footage and Extra for alternates. Enter the credited channel name. Use https://www.youtube.com/watch?v=VIDEO_ID or https://youtu.be/VIDEO_ID with the actual 11-character ID. Remove playlist and tracking parameters.
4. Use HH:MM:SS for both times, including leading zeros. End must follow Start. Check the range against the source duration.
5. Choose a unique filename stem of 1–96 ASCII letters, digits, underscores or hyphens, starting with a letter or digit. Omit the extension. Use a sequence number, creator and scene. Give each new selection a fresh stem.
6. Deliver Sources.csv, Get_Gameplay_HQ.bat, Download.ps1 and README.md together. Keep project lists, logs and media outside the shared repo. Test one source before downloading the full list.

7. Inspect source footage and select actual gameplay intervals before generating the CSV. Exclude intros, menus, build explanations and outros unless explicitly requested. If footage cannot be inspected, mark its timestamps unverified and do not invent them or substitute a full-video range.
8. Always use the current repository helper with explicit FFmpeg section extraction and final duration/size validation; never generate a simplified full-video downloader. Every chat-upload MP4 must be at most 512 MB (helper target: 500,000,000 bytes). Prefer shorter useful selections; verify actual bytes and duration, not estimated size. If a section fails, report it rather than falling back to a full video. Apply these rules to every game and video type.
