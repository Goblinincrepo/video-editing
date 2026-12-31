# Red Poster · approved design

Use this for a short claim with one unmistakable number. The approved Warlock example reads **DESTROY TOWER** above **150**. Keep the saved PNG as the master for that specific thumbnail. The [editable SVG](Red-Poster.svg) recreates its proportions for new work. The grain and character are separate from the reusable type.

## Build from the [checked character](README.md)

| Layer, back to front | Target at 1920 × 1080 |
| --- | --- |
| Paper | Warm ivory `#FAF4E9`, faint dry grain. Leave the field light and empty. |
| Headline | One tight line of solid near-black type, centered. About 80% of the width, from 1.5% to 18.5% of the canvas height. |
| Result | Flat vermilion `#ED100C`. Span 96% of the width, from 21% to 91% of the height. Keep the counters open. |
| Ground | One thin dry black skid below the supporting foot. A few small chips can follow the motion. |
| Character | Full-color, sharp, dark game model in front. Crest near x 54%, y 17%. Feet near y 98%. Let the weapon cross the type without erasing the number. |

The tension comes from a detailed character crossing flat type. No landscape, badge, stroke, outer frame, heavy shadow or added copy. Leave distinctive game colors intact.

**Warlock placement.** Center the head between the 5 and the 0. The spiked flail reaches across the 1, the leading knee crosses the base of the 5, and the focus sits over the left edge of the 0. Keep the 5's open gap and the 0's hole visible. For another pose, adjust position and scale to the new silhouette. For a different number, look for a comparable gap. If the copy has no number, use a different design unless the brief supplies a short hero word.

## Repeatable production

1. Work on a private copy of the SVG. Keep the [Anton font](../Graphics/Fonts/Anton.ttf) accessible via the relative path in the SVG or install that same face. Check the loaded face before export. Replace the contents of `headline` and `result`. Adjust the widths for the new copy. Preserve every requested word and digit.
2. Add the ground mark and the clean transparent pose to the empty groups in order. The hidden placement guide is a bounding box, never a stretch target. Fit proportionally. Keep the head and props clear. Remove guides and check the final 16:9 export at feed size with a timestamp overlay.
3. If the character needs generating, finish the pose first. For a generated composition, attach the original and that pose and adapt the prompt below. If the generator changes the text, use the editable type layers instead.

```text
Make one edge-to-edge 16:9 graphic game poster. The original screenshot sets
identity. Preserve the clean action pose like a photographic cutout in front of
flat typography. Match [identity details]. On warm ivory paper with subtle grain,
print “[headline]” in tight heavy black condensed type in one line across the top.
Under it, “[result]” in gigantic flat scarlet block shapes fills the remaining
width and almost all the height. Only those words and digits. Place the full
character across the lower center. Put the head in [gap], weapon over [edge],
feet at the bottom, with a thin dry ink skid underneath. Keep the result readable
from a distance. Maintain crisp original game materials against the flat print.
No scenery, gradients, outline, border, icons, logos or extra lettering.
```
