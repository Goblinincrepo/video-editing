# Goblin Inc editing workflow

For scripted videos follow [Narration and visual reference](General/Narration.md). Draft from text first. Record final mic and screen cues together once per section. Use separate gameplay and approved graphics.

Start with the approved brief and [repository index](README.md). Read only the guides for the current task, game and format. Keep the existing editorial and export quality checks.

## Keep editors' computers available

- Handle editing independently by default. Leave local GPU acceleration off unless the editor explicitly authorizes it for the current job. Do not routinely ask for GPU access.
- “It's fine to use the GPU for whatever task you need” or equivalent permission covers all useful GPU steps for this job on that editor's machine, including decoding, transcription, analysis, proxies, effects and rendering. Respect narrower limits and revocation. Permission expires when the job ends and never transfers to another editor or machine. Use supported tools only and keep shared defaults unchanged.
- Prefer an available, approved remote workspace for sustained processing. Check access to the originals, storage and runtime before scheduling a render. Get approval before sending private footage to a new provider or incurring new charges.
- Keep routine local tasks light. If remote processing is unavailable, continue with scripts, cue sheets and existing analysis. Flag heavy pending work instead of automatically saturating a coworker's CPU.
- Preserve original footage and precise source offsets. Use proxies only for review. Reuse transcripts and shot selections when their sources match. Recheck affected cues, credits, sync and chapters after timing changes.

## Preserve working versions

- Keep main as the production branch. Before each batch of changes, record the current main commit and create a fresh backup/YYYY-MM-DD-shortSHA branch at that commit if one does not already exist. Leave backup branches untouched.
- Work on a separate branch. Document what changed, what was checked and any limitations before merging. Record the commit used for each project in its handoff.
- For recovery, create a new branch from the chosen backup or recorded commit. Compare it with main and restore the affected files through a reviewed change. Preserve later unrelated work and avoid force pushes.
- A backup branch shares the repository's storage. Keep an independent copy of release snapshots in team-controlled storage. Keep private footage, fonts, textures and project assets outside this public repository and record their locations in the private handoff.

## Limit context without cutting review

- Resume from private project status, pending decisions and the affected cut IDs. Retrieve only the relevant transcript window, source ranges and review notes. Read [efficiency guidance](General/Efficiency.md) when planning a project.
- For scripts use General/Scripting.md. For picture edits use General/Editing.md and the relevant game's Editing.md. Follow applicable format overrides. Load General/Export.md during delivery. Open examples or archived instructions only for a specific question.
- Use the [project CLI](Tools/Editor/README.md) on an approved CPU worker. Keep full logs, media, project JSON, caches and model files outside Git. Report counts, changes and exceptions. Never infer verified gameplay, approval or token savings from automated checks.
