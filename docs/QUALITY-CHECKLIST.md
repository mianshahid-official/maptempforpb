# Quality checklist (run before every final render) - learned on Falklands v1/v2 and Rockall
1. Contact sheet of the --preview render every 0.5 s: no empty ocean shots, no tiny actors (an actor/vehicle should be >= ~100 px tall), no plate edges, no blotches/stains/glints, nothing overlapping.
2. **Every country/region named in the script has its AREA highlighted in its party colour at the spoken word** (STYLE-BIBLE 3b, `helpers.hl`).
3. Flags show correct colours (compare to the real flag). Characters stand on land / ships on sea; scale: characters smaller than places.
4. `grep WARN render.log` -> no text overlaps. Chips small, premium, never over actors' faces.
5. SFX: quiet, natural, each tied to a visible event; no constant bed. Check mean volume and peaks (loudnorm -14 LUFS).
6. Each beat tied to word times from `words.json` (forced alignment).
7. Thumbnails: same format as the video, 2-3 words, one highlighted word, map area highlighted in colour.

## v2.2 additions
8. Every country / region in the script has a **vivid area highlight** at the spoken word AND at least one mid-shot reminder (it stays tinted while the story is about it). Same colour for the same party all video.
9. Timeline overlay or date chip shows the year for every dated beat; numbers use a non-oldstyle font.
10. No plate edges in any view (check first and last frame of every shot at the widest camera key).
11. SFX map: each cue tied to a visible event, quiet, classy (seal, quill, bell, pluck, cello, geiger, slice); no bed.
12. Final render uses `ssaa 2.0`; compare a crop of a 1.0 vs 2.0 frame before committing the hour.
