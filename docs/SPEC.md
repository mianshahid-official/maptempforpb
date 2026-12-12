# scenes.json reference (the "video script" for the engine)

Everything on screen comes from ONE file: `workspace/<slug>/scenes.json`. Write it with a small Python script (`make_scenes.py`) using `geostory.helpers` (see `examples/falklands-war/make_scenes.py`) - it snaps points to land/sea, keeps timings readable and avoids JSON typos.
Render: `cd engine && python3 -m geostory.build ../workspace/<slug>/scenes.json --voice ../workspace/<slug>/voiceover.wav [--preview] [--procs N] [--frames A B] [--force] [--out file.mp4]`
`--preview` = every 3rd frame, 10 fps, fast draft. Finished frames are skipped on re-run (resumable); `--force` re-renders (use with `--frames A B` after fixing one shot). Video length = voiceover + `tail`.
Quick look at moments: `python3 engine/tools/check_frames.py workspace/<slug> 3.2 8.0 12.4 ...` -> `check.jpg` (full-quality frames at those seconds). The renderer prints `WARN` lines for text overlaps and cut-off characters.

## Top level
```json
{ "format":"9x16"|"16x9", "fps":30, "tail":1.0, "exposure":1.25, "voice":"voiceover.wav",
  "shots":[...], "transitions":[{"t":3.9,"type":"zoom|whip|flash|dip","dir":1}], "grade":[{"t0":53,"t1":56,"type":"cold|night|warm|desat|sepia","amt":.7}],
  "sfx":[{"t":3.2,"name":"boom","gain":.5}] }
```
All times are seconds on the voiceover (take them from `words.json`). NO captions. Audio has no music/ambient bed (a constant drone sounds like a generator).

## Map shot (real geography)
```json
{"type":"map","t0":0,"t1":6.2,"plate":"falk",
 "camera":[ {"t":0,"lonlat":[-60,-51],"view_km":700,"rot":-.3,"pitch":.5,"yaw":.1},
            {"t":3,"follow":"ship1","offset_km":[0,0],"view_km":300,"rot":.1,"pitch":.5},
            {"t":6.2,"lonlat":[-59.5,-51.7],"view_km":250,"rot":.4,"pitch":.45} ],
 "clouds":[{"t0":0,"t1":3,"seed":100,"cover":.6}], "spotlight":[{"t0":1,"ramp":1,"target":{"region":"Falkland"},"dim":.62,"boost":1.18}],
 "actors":[...], "fx":[...], "layers":[...], "tilt_shift":1.0, "ocean_life":true, "cloud_shadows":true }
```
* **camera**: keys; with >= 3 keys the path is a smooth spline (no stop-start). `view_km` = horizontal ground span on screen (smaller = closer). `rot` = rotation (rad), `pitch` = tilt (0 top-down .. .6 strong 3D), `yaw` = turn. `follow` = actor id: the camera tracks that actor (with `offset_km`). Every map shot needs >= 2 keys that differ in rot/pitch/yaw/zoom - never a flat zoom.
* **Sharpness**: at the closest view keep <= ~1.8 screen px per plate px. Plate km/px is in `plates/<name>.json` (`km_px`). If `view_km / km_px < 600`, build a tighter plate (or accept softness for short moves).
* spotlight target: `{"region":NAME}` | `{"polyline":[[lon,lat]..],"width_km":30}` | `{"point":[lon,lat],"radius_km":80}` | `{"actor":id}`. Focus brighter, rest dimmed (never black).
* ocean shimmer, sun glints, drifting cloud shadows and a tilt-shift blur at strong pitch are automatic.

### actors (things that exist on the map and MOVE, in lon/lat; sizes in km so they scale with the camera)
Common: `id`, `keys:[{"t","lonlat","ease":"lin|io|out|in","via":[lon,lat]}]` (positions are interpolated between keys; `via` bends the leg into a curve), `show:[t_in,t_out]`, `label`, `label_show`, `label_k`, `label_size`.
| kind | fields |
|---|---|
| `vehicle` | `asset`: warship, carrier, sub, jet, missile, boat, cargo, plane (top-down; `length_km`, `face`:"auto" (heading from motion), `wake` (default true), `sink:[t0,t1]` sinks/rolls/fades) |
| `char` | `char` (character id), `size_km` (height), `states`:[{"t","state"}] or state in keys, `jumps`:[{"t","dur","h"}], `shakes`:[{"t","dur"}], `gait`, `flip`, `fixed_px`. Walks automatically (bob + lean + dust) whenever its key positions move it. `attach`:"vehicleId" + `offset_km`:[along,across] puts it on a deck; set `walk_thresh`:1e9 to stop walking while the ship moves. |
| `prop` | `asset` (upright PNG from engine/geostory/assets: sheep_walk, crate, ballotbox, ballot ...), `size_km`, `grazing`, `lift`, `attach` |
| `flag` | `design`:"uk"|"ar"|"white", `size_km` (pole height), `raise:[t0,t1]` hoists the cloth, `show` |
Characters live on LAND only, boats on SEA only: snap with `G('plate').land(lon,lat,depth_km)` / `.sea(lon,lat,offshore_km)` / `.rand_land(bbox,n,seed)`.

### fx (stateless effects; `t0`, `t1`/`dur`)
`explosion`{lonlat|actor, size_km, seed, dur, style:"fire"|"dust"} | `smoke`{actor|lonlat, size_km} (lingering rising column) | `trail`{actor, style:"smoke|wake|bubbles|contrail", len, n, width_km} | `ripple`{lonlat|actor, radius_km, rings, color} (radar pulse / sonar / claim) | `beam`{lonlat} (light pillar for locations) | `sweep`{region|polyline, color, period} (light running along the coast - the standard highlight) | `muzzle`{lonlat, count, per, size_km} (small gun flashes) | `snow`{count, wind}.
Highlights must BUILD: spotlight -> sweep/ripple/beam -> actors arrive. Never a flat colour flood.

### map layers (lon/lat)
`label`{lonlat,text,dy,size} | `marker`{lonlat,label,label_dy} (pin + pulse + chip) | `measure`{a,b,text} (dashed line + chip) | `route`{points|[a,b]+via, color, dash} (dotted path that draws) | `region`{name,line,fill,color} (legacy outline+flood - avoid) | `border`{lines,color} | `traffic`{path,n,speed} (ships streaming) | `mchar`/`flag` legacy.
### screen layers (fractions of the frame)
`date`{text,t0,t1} (top slot, ONE at a time) | `stat`{from,to,decimals,prefix,suffix,label,pos,size} (count-up number chip) | `dots`{n,box:[x0,y0,x1,y1],color,t0,t1,label,t_out} (dot-matrix: 1 dot = 1 unit; fills left-to-right with the count) | `bubble`{icon:"island|chartdown|coin|flag_ar|flag_uk|spark",pos,r,tail:[±1,1],t0,t1} (thought bubble above a character) | `text`{text,pos,size,color} (use sparingly) | `bars`{title,rows:[[name,value,hi,color]...]} | `pictos` | `sticker`{file,pos,scale} | `char`{char,state,pos,h}.
Text appears ONLY in these premium chips (slim Quicksand/Cormorant, glass pill, dotted outline, ivory/silver/champagne/rose). Sizes: date 42, labels 30-36, stat 64-84, dots label 52-66 (px at 1080 wide; scaled automatically for 1920).

## Env shot (rendered 3D room/outdoor + 2D characters)
`{"type":"env","t0","t1","env":"junta","view":"main","camera":{"push":[1.0,1.1]},"characters":[{"id","at":[x,z],"height_m":1.0,"enter":{"from":[x,z],"t0","t1"},"script":[{"t","state"},{"t","jump":.12,"dur":.4},{"t","shake":.6},{"t","move_to":[x,z],"dur":1}],"exit":{"t0","t1","to":[x,z]}}],"layers":[bubble ...]}`
Floor coordinates in metres (see `engine/tools/env_grid.py`). In 9:16 the visible width at the characters' depth is only about +-1.2 m: keep `height_m` ~ 1.0 and x within +-0.7. Use `bubble` layers (icons) for thoughts; avoid speech text.

## transitions / grade / sfx
transitions: `zoom` (zoom-blur), `whip` (motion blur, `dir` +-1), `flash`, `dip`. Vary them; none twice in a row. grade types: night, cold, warm, desat, sepia.
sfx names: pop swish whoosh whoosh_big tick ding chime sonar boom explode_small missile torpedo bubbles jet horn bleat steps flag rifle splash cheer paper thud wind_gust.
Rule: ONE cue per visual event, aligned to the frame the event happens, gain <= .5 (the mixer scales and ducks them under the voice). No cue for things that do not visibly happen.

## v2.1 additions (Rockall level)
**Vehicles**: `rotor:[t_start,t_full]` + `rotor_k` (spinning helicopter rotor), `alt_keys:[[t,alt],...]` (lift-off / hover height, shadow separates), silhouette shadow follows heading, `wake:false` for stationary ships. New assets: `heli`, `trawler`, `pod`, `plaque` (more via `assets/make_assets_extra.js`).
**FX**: `zone` {lonlat|actor, radius_km, fill_a, color} pulsing claim/EEZ circle with tint + travelling dashes; `swell` {lonlat, radius_km, period, rings, width, spray} soft continuous foam rings + spray around a rock/ship; `downwash` {actor|lonlat, radius_km} rotor wash rings.
**Shot keys**: `shakes:[{t,dur,amp}]` camera shake on impacts; `cloud_shadows` now OFF by default; ocean has soft swell shading only (NO glints - they looked like stains).
**Layers**: `mbubble` {lonlat, icon, dx, dy, r, tail, t0, t1} icon bubble anchored to a map point (follows camera). Bubble icons: island chartdown coin flag_ar flag_uk spark binoc qmark cross scroll fish `asset:<png name>` `flag:<design>`.
**Flags** (correct RGB): uk ar sc ie is dk fo su white.
**helpers**: `hl(name,t0,t1,color)` / `hlpoly(polygon,...)` = MANDATORY country-area highlight, `PARTY` colour table.
**Camera tip (9:16)**: rotate the camera (`rot` = +-1.5708) so west-east lines/ships run UP the portrait frame - bigger actors, better use of the frame.

## v2.2 additions (Poland level: highlights, timeline, 4K-feel)
**Layers**: `zonefill` {polygons:[lon/lat rings], regions:[plate region names], color, t0, t1, fill_a, fill_s, out_s, clip:[polygons], land_only (default true: clips to the real coastline so hand-drawn borders never paint the sea), rim, rim_gain, sweep} = the MANDATORY area highlight (colour floods outward, glowing rim traces the border, light runs along it, soft pulse). Works in the polygon's screen box only (fast). Do not use giant polygons on tight close-ups (pitch makes far vertices project wildly) - use ripple/zone there.
`timeline` (put in `overlays`, drawn over every map shot): slim bottom line + year ticks + glowing marker whose year follows `key:[[t, year],...]`.
**Spec keys**: `overlays:[...]` global layers; `bloom:{thr,amt,sigma}` film-like glow; `ssaa:2.0` supersampling (renders 2x = 4K, delivers 1080p via INTER_AREA; `build.py --ssaa`, preview forces 1.0); shot `sat:<x>` or `[[t,sat],...]` keyed map saturation (map drains to grey, highlights stay vivid).
**FX**: `ash` {polygons, t0, dur, count, reverse, color} country dissolving into embers (or gathering back); `confetti` {lonlat, t0, dur, count}.
**Bubble icons**: note flask crown book (plus earlier ones). **Flags**: pl. **SFX**: seal quill scroll slice cello drum_roll pluck geiger clock church_bell crowd cannon sparkle.
**Stat/chips**: digits in Cormorant look like roman numerals ("III") - use `"weight":"ui_bold"` for numbers. Chips cannot show some Polish letters (ę, ł); ś works.
