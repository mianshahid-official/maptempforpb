# Characters (2D, with a 3D feel) - always created per video topic

`node engine/characters/make_sprites.js <characters.json> workspace/<project>/characters` -> `<id>/<state>.png` (transparent).
Characters are ROLE-based (a naval officer, a village elder, a colonial administrator...), never a likeness of a real person. Dress/hair/headwear/skin must fit the story's era and culture respectfully and accurately (no caricature, no stereotypes).

## Spec
```json
{ "characters":[ { "id":"argentine_general", "role":"...", "skin":"pale|light|tan|brown|dark", "head":"oval|round|square", "female":false,
   "hair":{"style":"short|side|curly|bun|long|bald|none","color":"#2a1d19"},
   "facial":{"style":"none|mustache|beard|goatee|stubble","color":"#2a1d19"},
   "eyewear":"none|round|aviator", "brows":11,
   "garment":{"type":"uniform|suit|coat|robe|civilian|labcoat","color":"#4a5a3a","accent":"#e6b830","shirt":"#e8e4d4","tie":"#2a2a2a","trim":"gold|silver|none","medals":true,"buttons":"double|single|none","epaulettes":true,"belt":false,"sash":"#8a1f2a"},
   "headwear":{"type":"none|peaked_cap|helmet|hardhat|beret|songkok|fez|turban|headscarf|crown|bicorne|fedora|pith","color":"#4a5a3a","badge":"star|anchor|wings|crest|none"},
   "states":[{"name":"idle","pose":"rest","expr":"neutral"}, ... ] } ] }
```
Poses: rest, point, cheer, salute, clasp, think. Expressions: neutral, talk, smile, grin, angry, worried, sad, shock (jaw drops to the chest, eyes bulge - use for big surprises). If `states` is omitted you get 13 defaults: idle talk smile angry worried shock point cheer think salute clasp hands_up (surrender) march. Headwear types now also include hardhat (workers), beret, helmet, peaked_cap, songkok, turban, fez, pith, crown, bicorne, fedora, headscarf.
Need something new (a new hat, uniform, prop, skin tone)? Extend `engine/characters/builder.js` (it is plain SVG code); keep the same face grid so every expression stays aligned.

## Look rules
* Peg-doll body (no legs), big head, glossy bevel + cast shadows + cloth texture = "3D feel". FACE is the priority: eyes/brows/nose/mouth on the fixed grid, symmetric, readable at thumbnail size.
* Each video gets its own cast chosen from the topic. Different people must look clearly different (skin, hair, headwear, garment colour). Reuse the same character id for the same person across the whole video.
* Size: in 16:9 env scenes `height_m` 1.25-1.4; in 9:16 env scenes ~1.0 (narrow view). On maps use map ACTORS (`kind:"char"`, `size_km` = view_km x 0.08-0.12) so they scale with the camera and stay smaller than the place they stand on.

## Physics & behaviour rules (non-negotiable)
* Feet stay on the floor plane. No floating, no flying, no teleporting, no standing inside walls/furniture/other characters (min 0.5 m spacing). Use `walkable`/`blocked` of the env.
* Movement is walking (constant speed 0.8-1.4 m/s, small bob), turning, gesturing, short real jumps (ballistic, <= 0.25 m), shaking when angry. Never "jump in the air" for fun; never spin in place.
* Characters can only interact with things they touch: hand-over objects travel in a straight/ballistic path from hand to hand; thrown things follow gravity.
* Reactions must match words: shock on surprising facts, talk while a line is spoken, smile/cheer on wins, worried on threats.
