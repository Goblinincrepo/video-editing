# Thumbnails

Give the editor a game screenshot and the exact copy. A pose, a design name or a previous approved image is optional. The editor does the visual analysis. For example, “Use this character lunging forward. Red Poster. DESTROY TOWER 150.”

| Request | Start here |
| --- | --- |
| New character or new pose, any game | Work through steps 1 and 2 below |
| Same approved pose, different copy or layout | Reuse the original and the clean pose. Go to step 3 |
| Character study only | Deliver the clean pose after step 2 and stop |
| Exact image, no changes | Retrieve the saved original. A new generation will differ |

## 1. Read the screenshot

Keep the original frame **A** untouched. Find the sharpest available view of the right skin and equipment. Read the pixels before using a class name. If the pose can stay, preserve the existing character cutout. If a matching action capture exists, prefer it. A generated pose is a reconstruction. Only the game asset or captured pixels can guarantee exact geometry and textures.

Write a short description from **this screenshot**. The editor fills in these details, even when the game is unfamiliar.

| What to inspect | What to record |
| --- | --- |
| Outline | Head width versus shoulders, highest point, empty spaces, body proportions, distinctive silhouette |
| Identity | Visible face or mask, expression, markings and two or three small details that make this specific skin recognizable |
| Equipment | Asymmetrical pieces, where straps and layers meet, which hand holds each prop, scale and attachment points. Use screen left and screen right. |
| Surface | Palette, material finish, wear, texture resolution, light direction and where any glow actually starts and ends |
| What would break the match | Name the most likely substitutions. Keep hidden details hidden and never mirror an asymmetric loadout by accident. |

For a creature, vehicle or stylized character, use its actual anatomy, joints, panels, markings and shading. Discard details from earlier characters. A different game's example can guide the composition only.

## 2. Make a clean pose B

Use A as the image input. Keep other thumbnails out of this pass. Keep the original head and torso viewing angle where possible. Get aggression from the line of the back, bent supporting leg, shoulder rotation and weapon path. Move connected parts together. Keep the full pose and extremities in frame on a quiet backdrop. When useful for compositing, also retain a clean transparent cutout without losing fine details.

Adapt this edit prompt to the visible details. Resolve every bracket before generating.

```text
Edit the supplied screenshot as another frame from the same game. One character.
Keep [specific silhouette, face, proportions and markings] exactly as shown.
Preserve [equipment by side and contact points] and [palette, material finish,
texture detail, shading and local effects]. Keep [features often redrawn] unchanged.
Change only the pose to [motion, supporting foot, torso angle and hand positions].
Keep [camera-facing surfaces] near the original viewing angle. Keep [weapon,
cloth or props] physically connected, with their weight following the motion.
Use the original rendering style and a quiet backdrop. Leave room for [extents].
No new equipment, scenery, lettering, outlines, border or lighting overhaul.
```

**Fidelity check.** Compare A and B side by side with the heads at the same display height. Check outline and negative space first, then the smallest identifying marks, number of limbs and digits, hand grips, equipment side, materials and effect color. Check the full silhouette for balance and intersecting parts. A beautiful replacement helmet is still a failure.

Fix a local mistake against A. If several details changed, restart from A with a smaller pose change. Avoid chaining revisions of revisions. If a new angle exposes unknown surfaces, choose a closer angle or use another frame in the same gear. Save the clean B separately. Reuse an accepted B without asking for approval again. Label an unreviewed study as a draft.

## 3. Compose with the same character

Use A for identity, B for pose, and at most one layout reference for placement. A conflicting helmet or weapon in a layout reference has no authority. For a layout-only change, retain the B pixels when possible. Recheck the finished character against A and B. One new layout must never become the source for the next character.

- [Red Poster](Red-Poster.md) uses a huge red result behind the full character. Approved design.
- [Purple Assault](Purple-Assault.md) uses a close attack and stacked type. Working design.

Keep the exact requested words and number. Use the requested style, with no automatic logo, class icon, frame or yellow stroke. If the user supplies an icon, preserve its actual artwork. Put text on a separate editable layer when exact font, spelling or placement matters.

## 4. Check and retain

- Check a 16:9 standalone image at full size and at about 320 × 180. Read the words and every digit without zooming. Check the lower-right timestamp area, bright and dark backgrounds, the silhouette and cutout edges. Correct failed checks before delivery.
- Keep A, B, the chosen layout and revisions in a private project folder. Preserve originals. Record the game and skin, reference filenames, key visual details, pose, exact copy, design revision, repo commit and approval state in the private handoff. Keep user images, project paths and private links out of this public repo.
- In a new chat resolve the named reference from the private files first. If unavailable, use the supplied screenshot and the guide. Never claim a recreation is the original.

### Worked example · Diablo IV Warlock

The standing capture has a **low, broad crest**. A red arch encloses an orange disk with dark spokes between two slim upturned blades. The visor is rounded and eyeless, with small uneven teeth and a broad pink tongue folding back inside the jaw. A tall cage, eyes, a long projecting tongue, bulky plate or red robes would change the skin.

Keep the slim pewter filigree over the ochre midriff, violet shoulder spines, pale markings on the divided purple cloth, asymmetric hip guard and exposed toes. Keep the square-link flail in the screen-left hand. The red and bronze focus floats just over the screen-right palm, with violet magic local to that arm.

The successful pose kept the visor facing the camera. The front knee bent into a low lunge, the rear leg stretched to screen right, the flail swung out to screen left and the other palm reached forward. The clean pose included the entire crest, both feet, the flail and the focus.
