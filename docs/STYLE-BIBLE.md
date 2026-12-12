# STYLE BIBLE - "GeoStory" look (every rule here is mandatory)

## 1. What the video is
Story-driven geopolitics / world-history video. A realistic satellite-style MAP is the stage; real 3D-rendered ENVIRONMENTS host 2D characters with a 3D feel; info-graphics (bars, counters, pictograms, stamps, year cards) explain numbers. Voiceover drives everything. NO captions, NO watermarks, NO source credits on screen, NO "news-paper" look.

## 2. Camera (this is the signature)
* Every map shot has a 3D camera move: zoom + rotate + pitch (tilt) + yaw/orbit, eased (io). Typical: start rotated/tilted overview -> swoop to the location -> settle top-down-ish (pitch 0.1-0.25). Never a flat, linear zoom alone.
* Zoom ratios: at most ~1.3 screen px per plate px at the closest point (no soft/blurry frames). Build a tighter plate rather than zooming past that.
* Cut between plates (world -> region -> close) with a zoom-blur or whip; keep transitions to ~1 per 6-8 s and vary them.
* Env shots: gentle push (1.0 -> 1.1), pan, or true 3D dolly via `path` views; never static for more than 4 s.

## 3. Light & highlight (updated)
* Highlights BUILD and are never flat colour floods: spotlight (focus brighter, rest dimmed ~60%, never black) -> `sweep` light running along the coast -> `ripple`/`beam` -> actors arrive. See docs/DIRECTION.md and docs/SPEC.md.

## 3b. (legacy notes)
* **Spotlight lighting**: when the story talks about a place, that area gets brighter (boost ~1.22) and the rest of the map is dimmed (~0.5) - never turned black. Move the spotlight with the story.
* **Build-up highlights**: a region/line/route is never "just on". Outline draws along the coast -> colour floods outward from the centre -> soft pulse. Routes draw with a moving head/icon. Counters count up. Stamps slam in with a ring pulse.
* Colour code: the subject = gold/yellow (255,196,40); rival A = red, rival B = blue, third party = purple/teal; danger/loss = red stamp; positive numbers = green glow. Keep the same colour for the same actor all video.
* Clouds only in establishing shots (parallax layers + soft ground shadows), dissolve before close-ups.


## 3b. MANDATORY: highlight every country/region the script talks about (user rule, Rockall feedback)
* Every country, region, island group or sea zone named in the voiceover gets its AREA highlighted on the map the moment it is spoken: outline draws along its border -> a rich, distinct colour fills outward (use `region` layer with `name`, or a polygon for sub-national areas such as Scotland, Faroes, a seabed claim) -> soft pulse -> it stays tinted (lower strength) while the story is about it.
* One colour per party for the whole video (e.g. UK = royal blue, Scotland = deep teal, Ireland = emerald, Iceland = ice cyan, Denmark = crimson-rose, a disputed seabed = amber hatched zone). Colours must be vivid and beautiful but never muddy; keep the same colour on the flag, the chip tint and the area. Never just a flag pin or a dotted route without the area.
* Disputed or claimed zones (EEZ, seabed, territorial sea) get their own filled + animated zone (`zone` fx or polygon region), not only a circle outline.
* Check in `ledger.md`: for every country/region word in the script there is a highlight beat at that exact word time. If the plate has no polygon for it (Scotland, Faroes inside Denmark...), draw a polygon from real coordinates.

## 4. Rhythm
* A new visual event every ~1.2-2.5 s (a label, an outline, a route, a stamp, a camera change). Map shots 3-8 s. At least every 10-15 s switch visual type: map -> env scene -> info-graphic -> map.
* Each beat is anchored to a spoken word (word timestamps), zero drift. Nothing new appears in the last 0.8 s before a hard cut.
* Anti-template ledger (`workspace/<project>/ledger.md`): for every shot write composition, camera path, transition, highlight type. No two neighbouring shots share the same camera path/transition/composition; no layout repeats across videos (change plate framing, colours of actors, order of mechanics, environment, cast).

## 5. Characters & environments
* Cast chosen from the topic (roles, era, country). 2D with a 3D feel; facial features and alignment are the priority.
* Realistic physics only: feet on floor, walking not teleporting, nothing inside walls/furniture, nothing floating, jumps are short ballistic arcs, thrown objects follow gravity, hand-overs travel hand to hand.
* On maps characters are small stickers (<= 28% frame height, <= 22% in 9x16) and never cover the location being discussed.
* Environments must be rich and era-correct (see docs/ENVIRONMENTS.md checklist). Rooms look best; outdoor scenes are stylised-3D - compensate with more props, haze, low sun, ground-level cameras, or keep them short and combine with map shots.

## 6. Sound
Voice is king. SFX are sparse, short, natural and quiet (gain .3-.5, auto-ducked under the voice): sonar, boom, jet, bleat, steps, flag, paper, rifle, splash, soft whoosh on transitions. NO music, NO ambient pad, NO constant noise (it sounds like a generator). Final loudness -14 LUFS integrated.

## 7. Hygiene gates (check on the QA sheet)
* Safe margins 6% from every edge; no text overlaps another element; no half-drawn/cut shapes; no clipped glyphs.
* Text on screen only for place names, years, numbers, short exclamations ("PAY UP!"); <= 4 words; one text item at a time per area.
* 16:9 and 9:16 are composed separately (different env views, plate framing, panel positions) - never crop one into the other.
* Format of text/icons scales with the frame; in 9:16 keep key action in the central 70% width.
* Sensitive content: no gore, no graphic violence, no hateful imagery, no real-person likeness, neutral treatment of disputes (show each claim), accurate maps (disputed borders dashed + neutral label).
