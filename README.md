# Goblin Inc · Video editing

Start with [AGENTS.md](AGENTS.md) for task selection and rule priority. Keep shared guidance presenter-neutral. Put each reusable rule at the broadest applicable level and link to it elsewhere. Update the task list when a format gains overrides.

- [Production guides](General/README.md) · [Examples](Examples/README.md) · [Archived first guide](General/Archive/Editing-Guide-v1.md)
- [Tools](Tools/README.md) · [Windows downloader](Tools/Downloader/README.md) · [Clip lists](Tools/Downloader/Generation.md)

## Make a thumbnail

Start with [Thumbnails](General/Thumbnails/README.md). Supply a game screenshot, the exact headline and a pose or layout if you have one. Keep the same character through revisions. [Red Poster](General/Thumbnails/Red-Poster.md) is the approved number-led design.

## Start a fresh guide from Goblin Studio

On the PC with the recordings, open the project and save it. Choose Create video and prepare the requested export for the current script, notes and imported screenshots. Leave the batches on disk. In a local Codex chat, give the exact project title, this repository and the requested deliverable. No upload or previous edit is required.

Start with [local source discovery](General/Narration.md#local-recordings-in-goblin-studio). Use the [Diablo 4 build guide](General/D4/Build-Guides/README.md) for that format and the [current chapter intros](General/Chapter-Intros/README.md) for major topic changes. Derive timing and shot choices from the new material. Keep an approved edit locked only when the user requests a revision of that edit.

## First pass for a new edit

Read [Editing](General/Editing.md), [Visual planning](General/Visual-Planning.md), [Edit sheet](General/Edit-Sheet.md), [Channel graphics](General/Graphics/README.md), [Editorial review](General/Editorial-QC.md) and [Export](General/Export.md) at one revision, plus only the relevant game, format and linked instructions. Prepare the [verified graphics kit](General/Graphics/kit.json) before styling. It carries the channel artwork, fonts and renderers across projects.

Map the spoken comparisons before building graphics. Decide viewer chapters independently of source files and full transitions. Check the opening, first version switch and ending against the cut. A file passing technical validation still needs editorial review.

Save only explicitly requested, approved project documents cleared for publication under `Examples/<Game>/<Project-Title>/`.

## Keep editors' computers available

- Handle editing independently. Respect GPU opt-outs. Use hardware acceleration on a permitted machine when the job authorizes it and a representative test shows a benefit. Follow the [rendering guidance](General/Export.md#rendering-and-reviews). Respect opt-outs and other workloads. Do not assume permission to use a coworker’s machine.
- Use the connected service first. If UI work is necessary, verify the intended browser profile and destination before acting. Release control as soon as the UI step is done. Continue rendering and monitoring without controlling the desktop whenever possible.
- Prefer an available, approved remote workspace for sustained processing. Check access to the originals, storage and runtime before scheduling a render. Get approval before sending private footage to a new provider or incurring new charges.
- Keep routine local tasks light. If remote processing is unavailable, continue with scripts, cue sheets and existing analysis. Flag heavy pending work instead of automatically saturating a coworker's CPU.
- Preserve original footage and precise source offsets. Use proxies only for review.
- Use the [project CLI](Tools/Editor/README.md) on an approved CPU worker.

## Preserve working versions

- Keep main as the production branch. Before each batch of changes, record the current main commit and create a fresh backup/YYYY-MM-DD-shortSHA branch at that commit if one does not already exist. Leave backup branches untouched.
- Work on a separate branch. Document what changed, what was checked and any limitations before merging. Record the commit used for each project in its handoff.
- For recovery, create a new branch from the chosen backup or recorded commit. Compare it with main and restore the affected files through a reviewed change. Preserve later unrelated work and avoid force pushes.
- A backup branch shares the repository's storage. Keep an independent copy of release snapshots in team-controlled storage. Keep private footage, fonts, textures and project assets outside this public repository and record their locations in the private handoff.
