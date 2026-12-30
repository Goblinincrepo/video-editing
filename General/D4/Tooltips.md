# Diablo 4 tooltip sourcing and automation

The goal is a consistent set of editing-ready assets that look like the in-game UI without requiring manual inventory screenshots for every video. Separate the source of game data from the visual renderer; an accurate build planner need not be the source of the final graphic.

## Candidate sources

| Source | Intended use |
| --- | --- |
| [D4Builds](https://d4builds.gg/) | Current item, skill and build data; candidate for automated tooltip capture. |
| [Wowhead](https://www.wowhead.com/diablo-4) | Current data and documented external tooltip rendering; candidate for automated capture. |
| [Duskforge](https://db.duskforge.gg/d4) | Versioned icon and game-data source; Flay retrieval tested via GitHub Actions, exact identity and coverage still require validation. |
| [Diablo4.gg](https://diablo4.gg/) | User-approved data source; verify current version and accessibility. |
| [Maxroll](https://maxroll.gg/d4) | Alternate data and build reference; preferred manual screenshot fallback for missing icons. |
| [Mobalytics](https://mobalytics.gg/diablo-4) | Build and mechanics cross-check; not the preferred final visual style. |
| [Fextralife](https://diablo4.wiki.fextralife.com/Diablo+4+Wiki) | Optional reference or image source if accessible and current. |
| [Blizzard patch notes](https://news.blizzard.com/en-us/diablo4) | Official change verification; not a complete visual asset database. |
| Current in-game screenshots | Ground truth for appearance and applicable displayed values. |

These are candidates, not certified data feeds. Availability, coverage, permissions and patch freshness must be verified for the relevant project. Do not assume a site is current merely because it lists the season. Do not use old or inaccessible endpoints as validated dependencies.

## Validation and selection

1. Test automated capture of representative tooltips from D4Builds and Wowhead (including embedded tooltips where supported). Respect source terms and access restrictions.
2. Compare captured results with a small set of authentic in-game references. Check icons, typography, backgrounds, rarity colors, borders, stat formatting and readability in a grouped 1080p overlay.
3. If an existing renderer is accurate enough, use it. Otherwise build a consistent in-game-style renderer using verified text and appropriately licensed assets. Do not present a reconstruction as an actual in-game screenshot.
4. Validate coverage across relevant categories: items, aspects, skills and upgrades, passives, class mechanics, seasonal effects, Paragon, runes and Tempers. A simple item capture does not prove support for other categories.
5. Cross-check disputed values against the relevant patch and in-game evidence when available. Flag conflicts rather than picking a value silently. Distinguish confirmed displayed text from inferred mechanics.

## Missing icon fallback

Attempt automated retrieval of the exact icon first, using the resolved entity, class, variant and game version. Validate its identity, not just whether the image downloads successfully. Check whether the in-game tooltip category actually requires an icon.

If a required icon cannot be reliably located, retrieved or identified, promptly ask the user to take a screenshot from Maxroll showing that specific icon. Provide the exact asset name, class, variant and relevant Maxroll page or build guide link when verified. Group multiple missing icons into one concise request. Ask for screenshots rather than requiring the user to download individual image files or search game texture archives. Crop the icon from the supplied screenshot, preserving its proportions and using the correct in-game frame. Record the screenshot as the icon source in the manifest.

Continue processing assets with verified icons while the missing ones remain flagged. Do not use unrelated artwork, AI-generated substitutes or unverified candidate icons, and do not mark an incomplete tooltip as production-ready.

## Batch asset contract

- Input: deduplicated list of required tooltip names, category, class or variant if ambiguous, target game version and language (English by default). Include all related effects required by the edit sheet.
- Output: individually cropped, high-resolution PNGs with transparent surroundings where appropriate, consistent scale and no unrelated site interface. Preserve readable text and original icon proportions; do not strip required attribution.
- Maintain a manifest recording requested name, resolved identity, source URL or reference, version, retrieval date, renderer and output filename, plus validation status and any conflicts. Keep manual captures and reconstructions distinguishable.
- Cache by resolved identity, variant, language, patch and renderer revision; invalidate when relevant data or styling changes. Do not silently reuse an old patch's assets.
- Report missing, ambiguous or unverified assets explicitly. Never substitute a similarly named effect or invent tooltip text. Review the complete batch at intended editing scale before approval.

## Rarity references

Use the December 30 Fists of Fate reference for Uniques. Keep the panel charcoal grey through the header, with restrained champagne trim, muted tan gold lettering and neutral affixes. Reserve the warm burnt orange header fading to near black and saturated orange lettering for Legendary equipment and Aspects, as in Crushing Screamseal. Preserve artwork, roll highlights, rarity-specific framing and the correct layout for each type. Use the references for appearance only.

The [V12 review batch](../../Tools/Tooltip-Generator/D4/README.md) supersedes V11 for rarity color review. Verify against both originals before approving new outputs.

## Implementation status

The [V11 review implementation](../../Tools/Tooltip-Generator/D4/README.md) is available. It preserves the original texture renderer, six category layouts, corrected text alignment, spacing refinements and a historical icon acquisition experiment. It still depends on private inputs and historical review assets; automated name resolution and production validation are incomplete. Keep implementation separate from this policy.
