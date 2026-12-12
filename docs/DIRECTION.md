# DIRECTION - how to turn a voiceover into an animated film (the part that makes the video good)

Principle: **every sentence must be SHOWN, not just illustrated.** The viewer should be able to mute the video and still follow the story. Boring = a static map with a label. Good = the thing the narrator says is happening on screen, right on the word.

## 1. Build the beat sheet from words.json
For each sentence write one line in `ledger.md`: `time range | spoken words | what physically happens | camera | highlight | sfx`. Then check: no two neighbouring beats share camera path / transition / composition; a new visual event at least every ~2 s; no shot longer than ~8 s without a new actor/effect; alternate map / env scene / info-graphic every 10-15 s.

## 2. Sentence -> visual mapping (use these, invent variants; never repeat the same one twice in a row)
| the narrator says... | show this |
|---|---|
| a distance / size | `measure` line drawing between two pins + chip ("480 km"); a plane (`vehicle jet`) flying the route with contrail + count-up `stat` |
| a place / country | camera swoop to it, **its whole area highlighted in a vivid colour at the spoken word (`region` fill + `sweep`; see STYLE-BIBLE 3b - mandatory)**, `spotlight`, small `label`/`marker`; add `ripple` for emphasis |
| an army/navy/air movement | actors that move: ships with wakes, jets with contrails, troops walking in file (7 small `char`s staggered), landing boats -> soldiers step ashore. NEVER arrows. |
| a landing / arrival | boats (`vehicle boat`) cross the sea, `char`s appear at the shore point and walk inland |
| a battle / hit | `muzzle` flashes, `explosion` + `smoke`, ship `sink`, `jet` + `missile` actors with `trail`, `torpedo` (`missile` asset) with bubble trail; keep it non-graphic (no bodies/blood) |
| surrender / peace / agreement | `flag` actor (`white`/`uk`/`ar`) raised, characters in `hands_up`/`cheer`, `jumps` |
| a claim / dispute | two characters planting competing flags, swapping them (`flag` actors with `show` windows), `ripple` rings from each; or dashed `route` from coast to territory |
| power / decision / planning | env room: characters walk in, `bubble` icons above them show what they think (island icon, falling chart, coin, flag) |
| economy / money / trade | bubble `chartdown`/`coin`; `stat` counter; `traffic` ships streaming; `bars` only if comparing 3+ values |
| time passing / "days" | `dots` (1 dot = 1 day) filling with ticks, number chip counting |
| casualties / people | `dots` (1 dot = 1 person) in sober colours, sequential groups, number chips; no gore, no stamps, no jokes |
| a vote / election | ballot box `prop`, islanders walking in with `ballot` props arcing into the box, `stat` count-up |
| a date | `date` chip (top slot) - one at a time |
| "still today" / unresolved | final pull-back camera, dashed claim route, both names (`label`s) stacked with `dy` offsets |

## 3. Camera language (signature = 3D)
* Map shots: >= 3 keys when longer than 3 s (smooth spline); change rot/pitch/yaw/zoom between keys; use `follow` when something travels (ship, fleet leader, marching file). Typical swoop: start rotated +-0.3..0.5 rad and tilted .45-.6, end settled (pitch .35-.45).
* Scale rhythm: wide (700-1500 km) -> region (250-500) -> action (60-150 km). A character should be 70-140 px tall in the action view (size_km = view_km * 0.08..0.12).
* Transitions: whip (change of place/time), zoom (same place, push), flash (shock), dip (mood change). Max one every ~4 s; alternate direction.
* Sharp zooms: never zoom past ~1.8 screen px per plate px; build a tight plate for close action.

## 4. Characters on the map
* Role-based cast per story (see CHARACTERS.md), 2D-with-3D-feel. They are SMALLER than the place (<= 1/3 of a coastline in view).
* Real physics: feet on land (`G.land(...)`, depth >= .3 km), boats on sea (`G.sea(...)`); no gliding over water, nothing floating, no standing inside each other (>= 4 km apart at view 100 km; use `rand_land(..., mind=)`), jumps <= .25 body heights, hand-overs travel hand to hand, thrown/dropped things follow arcs.
* Facial reactions match the line: angry/shock/worried/smile/cheer/hands_up. Shock (jaw-drop) only for big surprises.
* A speaking character does not need text: use a `bubble` icon or just body language.

## 5. Text policy (strict)
* No captions. No giant text. No stamps. No text on top of characters. Max 3 text chips visible at once; each 1-4 words.
* Allowed: `date` (top centre), place `label`/`marker` (small, with leader line), `stat` numbers, `dots` number chips, final name pair.
* Style is fixed by the engine: slim font, glass pill, dotted outline, ivory/silver/champagne/rose. Never red/yellow/blue text, never thick strokes.
* After every preview: read the WARN lines; fix any overlap by moving the label (`dy`, `label_dy`, `label_k`) or the shot's camera.

## 6. Sound policy
* Voice first. SFX are quiet (gain .3-.5), short and natural (sonar, boom, jet, bleat, steps, flag, paper, rifle, splash). One cue per visible event, on its frame. No music, no ambient pad, no constant noise. Auto-ducked under the voice. Loudness -14 LUFS.

## 7. Never
Flat colour floods as highlights | generic arrows | big stamps/words (WAR, SUNK) | floating/teleporting characters | characters bigger than the place | empty shots | the same composition twice | overlapping text | reusing a 16:9 render in 9:16 (rebuild env views and plate framing per format) | graphic violence | taking sides in disputes (show both claims; neutral wording; both names for disputed places).
