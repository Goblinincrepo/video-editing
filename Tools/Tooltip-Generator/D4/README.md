# Diablo IV tooltip generator — V12 rarity review

Run `python d4_v12.py` with the same private inputs as V11 below. Outputs use separate V12 names. Compare Insatiable Fury, The Hemat Stone and Litany of Sable with the Fists of Fate reference. Compare Aspect of Metamorphosis with the warm Crushing Screamseal palette. V12 renders that aspect directly. Check that its original icon is available. The batch has no standalone Legendary equipment layout.

Check the cards side by side at 1080p before approving. Keep V11 as the fallback. Use a new asset revision and renew approvals after rendering.

# Diablo IV tooltip generator — V11 review baseline

This directory preserves the cumulative renderer developed during Season 16 production, including the exact V11 batch script, its V3 texture helper and V10 predecessor. It is a review-stage implementation, not a fully generalized or verified production generator.

## Visual conventions

- Skill: original framed icon centered over the border, mixed-case centered title, class-specific tags, statistics and damage footer. Omit learning-status labels.
- Skill variant: diamond icon, muted parent skill heading, bold variant title, separator, effect, and modifier restriction when applicable.
- Unique: original rarity textures, gold uppercase heading, artwork at upper right, rarity/type, item power, tightly spaced damage/armor statistics, affixes, highlighted power, applicable flavor text and source. Use build-guide affixes where confirmed; label illustrative selections, never invent rolls.
- Legendary Aspect: original rarity background, square holder with circular icon, centered title and orange subtitle/effect. Resource green, Offensive red, Mobility yellow, Utility purple; defensive unverified.
- Class mechanic: no header icon unless shown in game. Granted skills use the corresponding inline footer icon.
- Use original exported game textures, PT Serif substitute typography, shared baselines, whole-prefix width measurements, underlining, highlighted values and content-driven height. V11 reduces the Litany Item Power–DPS gap and removes 40 px of unused Trample footer padding.
- Check each output against the in-game reference, at normal editing scale. Do not equate a successful image download with correct icon identity.

## Reproduce the existing V11 review batch

Python 3.11+ with Pillow. Install dependencies with `python -m pip install -r requirements.txt`. The archived scripts are intentionally preserved as written; run in a private workspace containing the scripts and the following existing inputs:

| Private input | Purpose |
| --- | --- |
| Texture Files.zip | User-exported transparent game textures and TexFrames; original archive naming/layout retained |
| d4-batch-icon-candidates.zip | Historical icon candidates, not a verified catalog |
| d4-exact-icon-review.zip | Exact-label extraction results |
| d4_v7_batch/02_druid_trample.png | Approved earlier Trample render |
| d4_v10_assets/manifest.json and V10 PNGs | Earlier approved/review cards copied forward by V11 |
| PT Serif fonts | Installed locally; the preserved script expects PTF55F.ttf, PTF75F.ttf, PTF56F.ttf under /usr/share/fonts/truetype/paratype/; adapt path to local installation if necessary |

Run `python d4_v11.py` in that workspace. Outputs: d4_v11_assets/, manifest, contact sheet and ZIP. The script currently uses a fixed Season 16 queue, hard-coded asset archive paths and some inherited raster cards. It is not a fresh patch resolver and cannot run from a clean clone alone. The historical manifest under examples/ records limitations and provenance; it is not a new source of current data.

No Blizzard artwork, extracted textures, screenshots, fonts, or rendered media are tracked. Keep those inputs privately and obtain permission where needed. Do not publish them with source code.

## Icon retrieval

The successful GitHub Actions Flay test established network access to Duskforge and artifact retrieval. The later exact-label experiment is preserved in experiments/d4-icon-smoke.yml as reference only, not activated on main. It remains incomplete: parent skill labels repeated inside upgrade entries can create ambiguity, and some mechanic labels have no separate icon. Resolve by exact database record/category, distinguishing skill from upgrade URLs, and visually verify. Never promote broad candidate archives to approved icon catalogs.

If exact automated retrieval fails, ask for the missing Maxroll screenshot in one grouped request with exact names and links where known. Crop the supplied icon, record provenance, and continue the verified batch. No fake or substituted artwork.

## Next implementation work

Move project-specific records and input paths out of the renderer; replace historical raster carry-forward with data-driven templates; validate icon selection, patch-specific values and exact guide affixes. See [editing policy](../../../General/D4/Tooltips.md). Do not reuse historical Season 16 data for a new patch.
