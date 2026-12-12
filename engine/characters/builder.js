// builder.js - parametric 2D-with-3D-feel peg-doll characters, built per video topic from a JSON spec.
// node make_sprites.js spec.json outdir   (spec = {characters:[{id,role,skin,head,hair,facial,eyewear,female,garment,headwear}], states:[...]} )
const L = require('./lib.js');
const { defs, wrap, floor, M, O, chain, stripCuff, eye, brow, nose, mouth, head, HEADS, sparkle } = L;
const BODY = 'M128 338 C118 300 168 284 250 284 C332 284 382 300 372 338 C398 428 424 520 420 584 C382 610 118 610 80 584 C76 520 102 428 128 338Z';
// ---- colour helpers
const hx = (c) => { c = c.replace('#', ''); return [parseInt(c.slice(0, 2), 16), parseInt(c.slice(2, 4), 16), parseInt(c.slice(4, 6), 16)]; };
const tohex = (a) => '#' + a.map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
const shade = (c, k) => tohex(hx(c).map(v => k >= 0 ? v + (255 - v) * k : v * (1 + k)));
const tri = (c) => [shade(c, .28), c, shade(c, -.42)];
const SKINS = { pale: ['#f6d8bd', '#e8b690', '#bf845b', '#9a643f'], light: ['#f0c79c', '#dba070', '#b27647', '#8f5a33'], tan: ['#e0a878', '#c58652', '#9a5f35', '#7a4724'], brown: ['#c28a5e', '#a06b3e', '#7a4c27', '#5a361b'], dark: ['#8a5a3a', '#6a4128', '#4a2c1a', '#33200f'] };
const OUTL = { pale: '#5a3320', light: '#5a3320', tan: '#4a2a16', brown: '#3a2010', dark: '#24140a' };
const HAIRC = '#2a1d19';
function palette(c) {
  const g = c.garment || {}, hw = c.headwear || {}, sk = SKINS[c.skin] || (Array.isArray(c.skin) ? c.skin : SKINS.tan), main = g.color || '#2f4a7a', acc = g.accent || '#e6b830';
  const gold = ['#fff0a8', '#e6b830', '#8a6210'], silver = ['#f4f7fa', '#b4bdc6', '#6a747e'];
  return { coat: tri(main), coatOl: shade(main, -.75), shirt: tri(g.shirt || '#f3f1ea'), vest: tri(g.tie || '#7a1f2a'), hat: tri(hw.color || main), gold: g.trim === 'silver' ? silver : gold, leather: ['#6a4a32', '#3a2616', '#1a0f08'], sash: tri(g.sash || acc), facial: tri((c.facial && c.facial.color) || HAIRC), hair: tri((c.hair && c.hair.color) || HAIRC), accent: tri(hw.accent || acc),
    skin: sk, hand: [sk[0], sk[1], sk[2]], skinOl: typeof c.skin === 'string' ? OUTL[c.skin] || '#4a2a16' : '#4a2a16' };
}
const metal = '<linearGradient id="gMetal" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".5" stop-color="#aab4be"/><stop offset="1" stop-color="#55606b"/></linearGradient>';
// ---- garments (drawn behind arms)
function garment(c, P) {
  const g = c.garment || {}, type = g.type || 'uniform', ol = P.coatOl; let s = '';
  const hem = `<path d="M82 574 C140 606 360 606 418 574" fill="none" stroke="${g.trim === 'none' ? 'none' : 'url(#gGold)'}" stroke-width="6" stroke-linecap="round"/>`;
  const folds = `<g fill="none" stroke="${ol}" stroke-width="3" stroke-linecap="round" opacity=".38"><path d="M118 520 Q108 556 118 592"/><path d="M382 520 Q392 556 382 592"/><path d="M165 540 Q158 566 164 598"/><path d="M335 540 Q342 566 336 598"/></g>`;
  const bodyFill = `<path d="${BODY}" fill="url(#gCoat)" ${O(ol, 4)}/>`;
  if (type === 'robe') {
    s += M(bodyFill) + folds + M(`<path d="M214 288 L250 330 L286 288 C270 280 230 280 214 288Z" fill="url(#gShirt)" ${O(ol, 3)}/>`, { vol: 'volS', cast: 'castS' });
    s += M(`<path d="M196 292 C220 312 280 312 304 292 L316 318 C280 344 220 344 184 318Z" fill="url(#gAccent)" ${O(ol, 3)}/>`, { vol: 'volS', cast: 'castS' });
    s += M(`<path d="M92 500 Q250 534 408 500 L412 548 Q250 582 88 548Z" fill="url(#gSash)" ${O(P.coatOl, 3.4)}/>`, { vol: 'volS', cast: 'castS' }) + `<path d="M250 296 L250 596" stroke="${ol}" stroke-width="2.4" opacity=".5"/><path d="M92 526 Q250 560 408 526" fill="none" stroke="url(#gGold)" stroke-width="3" opacity=".8"/>`;
    if (g.trim !== 'none') s += `<path d="M250 340 L250 600" stroke="url(#gGold)" stroke-width="5" opacity=".85"/>` + hem;
  } else if (type === 'suit' || type === 'coat') {
    s += M(bodyFill) + folds + M(`<path d="M196 288 L250 420 L304 288 C282 280 218 280 196 288Z" fill="url(#gShirt)" ${O('#8c93a0', 3)}/>`, { vol: 'volS', cast: 'castS' });
    s += `<g filter="url(#castS)"><path d="M250 308 L236 320 L250 334 L264 320Z" fill="url(#gVest)" ${O('#000', 2.4)}/><path d="M250 334 L234 410 L250 440 L266 410Z" fill="url(#gVest)" ${O('#000', 2.4)}/></g>`;
    s += M(`<path d="M172 296 C150 340 144 420 164 500 C196 480 216 440 224 400 L204 352 L222 322 L192 300Z" fill="url(#gCoat)" ${O(ol, 3.6)}/>`, { vol: 'volS' }) + M(`<path d="M328 296 C350 340 356 420 336 500 C304 480 284 440 276 400 L296 352 L278 322 L308 300Z" fill="url(#gCoat)" ${O(ol, 3.6)}/>`, { vol: 'volS' });
    s += `<circle cx="250" cy="452" r="7" fill="url(#gGold)" stroke="#6a4a0e" stroke-width="1.6"/><path d="M250 440 L250 596" stroke="${ol}" stroke-width="2.4" opacity=".55"/>`;
    if (g.medals) s += `<g filter="url(#castS)"><rect x="296" y="372" width="22" height="30" rx="3" fill="#7a1f2a" stroke="#000" stroke-width="1.5"/><circle cx="307" cy="410" r="11" fill="url(#gGold)" stroke="#6a4a0e" stroke-width="2"/></g>`;
    if (type === 'coat') s += `<path d="M196 292 C220 330 280 330 304 292 L310 312 C280 350 220 350 190 312Z" fill="url(#gAccent)" stroke="#000" stroke-width="2" opacity=".95"/>`;
  } else if (type === 'civilian') {
    s += M(bodyFill) + folds + M(`<path d="M210 288 L250 340 L290 288 C270 280 230 280 210 288Z" fill="url(#gShirt)" ${O(ol, 3)}/>`, { vol: 'volS', cast: 'castS' });
    s += `<path d="M250 340 L250 596" stroke="${ol}" stroke-width="2.4" opacity=".5"/><g fill="url(#gShirt)" stroke="${ol}" stroke-width="1.6" opacity=".9"><circle cx="250" cy="372" r="5"/><circle cx="250" cy="420" r="5"/><circle cx="250" cy="468" r="5"/></g>`;
    s += M(`<path d="M92 500 Q250 530 408 500 L410 520 Q250 550 90 520Z" fill="url(#gLeather)" ${O('#1a0f08', 3)}/>`, { vol: 'volS', cast: 'castS' }) + `<rect x="232" y="502" width="36" height="28" rx="5" fill="url(#gGold)" stroke="#6a4a0e" stroke-width="2.4"/>`;
  } else if (type === 'labcoat') {
    s += M(bodyFill) + folds + M(`<path d="M190 292 L250 440 L310 292 C285 282 215 282 190 292Z" fill="url(#gVest)" ${O('#0e3c38', 3)}/>`, { vol: 'volS', cast: 'castS' }) + `<path d="M250 440 L250 596" stroke="${ol}" stroke-width="3"/>`;
  } else { // uniform
    s += M(bodyFill) + folds + hem;
    s += M(`<path d="M192 292 L250 398 L308 292 C282 282 218 282 192 292Z" fill="url(#gShirt)" ${O('#8c93a0', 3)}/>`, { vol: 'volS', cast: 'castS' });
    s += `<g filter="url(#castS)"><path d="M250 322 L232 398 L250 440 L268 398Z" fill="url(#gVest)" ${O('#000', 2.4)}/><path d="M250 308 L236 320 L250 332 L264 320Z" fill="url(#gVest)" ${O('#000', 2.4)}/></g>`;
    s += M(`<path d="M170 294 C148 340 142 420 162 500 C196 480 216 440 224 400 L206 352 L222 322 L196 304Z" fill="url(#gCoat)" ${O(ol, 3.6)}/>`, { vol: 'volS' }) + M(`<path d="M330 294 C352 340 358 420 338 500 C304 480 284 440 276 400 L294 352 L278 322 L304 304Z" fill="url(#gCoat)" ${O(ol, 3.6)}/>`, { vol: 'volS' });
    s += `<path d="M170 298 C150 342 144 420 164 496" fill="none" stroke="url(#gGold)" stroke-width="3.4"/><path d="M330 298 C350 342 356 420 336 496" fill="none" stroke="url(#gGold)" stroke-width="3.4"/>`;
    if ((g.buttons || 'double') !== 'none') s += `<g fill="url(#gGold)" stroke="#6a4a0e" stroke-width="2">` + [424, 470, 516].map(y => (g.buttons === 'single' ? `<circle cx="250" cy="${y}" r="8"/>` : `<circle cx="214" cy="${y}" r="8"/><circle cx="286" cy="${y}" r="8"/>`)).join('') + `</g>`;
    if (g.medals) s += `<g filter="url(#castS)"><rect x="292" y="360" width="20" height="28" rx="3" fill="#b02a3a" stroke="#000" stroke-width="1.5"/><rect x="316" y="360" width="20" height="28" rx="3" fill="#2f6fcf" stroke="#000" stroke-width="1.5"/><circle cx="314" cy="402" r="11" fill="url(#gGold)" stroke="#6a4a0e" stroke-width="2"/></g>`;
    if (g.sash) s += M(`<path d="M150 300 L330 520 L300 540 L130 330Z" fill="url(#gSash)" ${O('#000', 2.4)}/>`, { vol: 'volS', cast: 'castS' });
    if (g.epaulettes !== false) s += [[146, 326, -24], [354, 326, 24]].map(([x, y, a]) => `<g transform="translate(${x} ${y}) rotate(${a})" filter="url(#cast)"><g filter="url(#volS)"><rect x="-34" y="-12" width="68" height="24" rx="8" fill="url(#gCoat)" ${O('#000', 3)}/><g stroke="url(#gGold)" stroke-width="4.4" stroke-linecap="round"><path d="M-18 -9 v18 M-4 -9 v18 M10 -9 v18 M24 -9 v18"/></g></g></g>`).join('');
  }
  if (g.belt) s += M(`<path d="M86 488 Q250 522 414 488 L416 514 Q250 548 84 514Z" fill="url(#gLeather)" ${O('#1a0f08', 3.4)}/>`, { vol: 'volS', cast: 'castS' }) + `<rect x="226" y="496" width="48" height="34" rx="7" fill="url(#gGold)" stroke="#6a4a0e" stroke-width="3"/>`;
  return s;
}
// ---- hair / headwear / eyewear / facial hair
function hairBack(c) { const h = c.hair || {}; const st = h.style || 'short'; let s = '';
  if (st === 'bun') s += M(`<circle cx="250" cy="66" r="42" fill="url(#gHair)" ${O('#050303', 3.6)}/>`);
  if (st === 'long') s += `<g filter="url(#cast)"><g filter="url(#vol)"><path d="M112 150 C84 230 92 330 120 400 L380 400 C408 330 416 230 388 150 C370 90 130 90 112 150Z" fill="url(#gHair)" ${O('#050303', 3)}/></g></g>`;
  if (['short', 'side', 'curly'].includes(st)) s += `<g filter="url(#castS)"><path d="M120 152 C104 190 108 226 124 248 C132 220 132 190 140 158Z" fill="url(#gHair)" ${O('#050303', 3)}/><path d="M380 152 C396 190 392 226 376 248 C368 220 368 190 360 158Z" fill="url(#gHair)" ${O('#050303', 3)}/></g>`;
  return s; }
function hairFront(c, hat) { const h = c.hair || {}; const st = h.style || 'short'; if (st === 'none' || st === 'bald') return '';
  if (st === 'curly') return `<g filter="url(#castS)">` + [132, 164, 198, 232, 266, 296].map((x, i) => `<circle cx="${x}" cy="${86 - (i % 2) * 4}" r="21" fill="url(#gHair)" ${O('#0b0705', 2.5)}/>`).join('') + `</g>`;
  if (st === 'side' || st === 'bun' || st === 'long') return `<g filter="url(#cast)"><g filter="url(#vol)"><path d="M122 178 C118 110 176 86 250 86 C324 86 382 110 378 178 C366 142 330 122 284 118 C262 150 214 160 168 140 C142 150 128 164 122 178Z" fill="url(#gHair)" ${O('#050303', 3.6)}/></g></g>`;
  return `<g filter="url(#cast)"><g filter="url(#vol)"><path d="M122 168 C120 108 178 86 250 86 C322 86 380 108 378 168 C362 132 320 116 250 116 C180 116 138 132 122 168Z" fill="url(#gHair)" ${O('#050303', 3.4)}/></g></g>`; }
function eyewear(c) { const e = c.eyewear || 'none'; if (e === 'none') return '';
  if (e === 'round') return `<g filter="url(#castS)"><path d="M176 196 L122 188 M324 196 L378 188" stroke="#2a2a2a" stroke-width="5" stroke-linecap="round"/><g fill="#cfeef0" fill-opacity=".14" stroke="#2a2a2a" stroke-width="6"><circle cx="206" cy="200" r="31"/><circle cx="294" cy="200" r="31"/></g><path d="M236 196 Q250 188 264 196" fill="none" stroke="#2a2a2a" stroke-width="5" stroke-linecap="round"/></g><path d="M188 182 Q200 172 214 176 M276 182 Q288 172 302 176" stroke="#fff" stroke-width="4" stroke-linecap="round" fill="none" opacity=".7"/>`;
  const lens = (cx, cy) => `<path d="M${cx - 37} ${cy - 24} h74 c5 0 7 3 6 8 c-4 26 -20 42 -43 42 c-23 0 -39 -16 -43 -42 c-1 -5 1 -8 6 -8z" fill="rgba(70,48,28,.55)" stroke="#c9972a" stroke-width="6" stroke-linejoin="round"/><path d="M${cx - 30} ${cy - 14} q14 -8 34 -4" stroke="#fff" stroke-opacity=".5" stroke-width="5" fill="none" stroke-linecap="round"/>`;
  return `<g filter="url(#castS)"><path d="M118 186 H382" stroke="#c9972a" stroke-width="5" stroke-linecap="round"/>${lens(206, 204)}${lens(294, 204)}<path d="M244 192 q6 -6 12 0" fill="none" stroke="#c9972a" stroke-width="5"/></g>`; }
function facialHair(c) { const f = c.facial || {}; const st = f.style || 'none'; if (st === 'none') return '';
  const stash = `<g filter="url(#cast)"><g filter="url(#vol)"><path d="M250 254 C230 240 196 246 188 258 C176 248 170 232 180 220 C166 232 160 254 180 268 C204 282 236 272 250 262 C264 272 296 282 320 268 C340 254 334 232 320 220 C330 232 324 248 312 258 C304 246 270 240 250 254Z" fill="url(#gBeard)" ${O('#050303', 3)}/></g></g>`;
  if (st === 'mustache') return stash;
  if (st === 'stubble') { let q = 5; const r = () => (q = (q * 16807) % 2147483647) / 2147483647; return `<g clip-path="url(#hc)" opacity=".4" fill="#2b201b">` + Array.from({ length: 240 }, () => `<circle cx="${(134 + r() * 232).toFixed(1)}" cy="${(250 + r() * 62).toFixed(1)}" r="${(.9 + r() * .9).toFixed(1)}"/>`).join('') + `</g>`; }
  if (st === 'goatee') return `<g filter="url(#cast)"><g filter="url(#vol)"><path d="M214 300 C220 330 236 346 250 348 C264 346 280 330 286 300 C270 312 230 312 214 300Z" fill="url(#gBeard)" ${O('#050303', 3)}/></g></g>` + stash;
  return `<g filter="url(#cast)"><g filter="url(#vol)"><path d="M130 214 C124 260 142 294 188 312 C210 324 236 332 250 352 C264 332 290 324 312 312 C358 294 376 260 370 214 C358 242 330 252 300 252 L200 252 C170 252 142 242 130 214Z" fill="url(#gBeard)" ${O('#050303', 3.6)}/></g></g>`; }
function skullBadge(b, cx, cy) { if (!b || b === 'none') return ''; const star = `<path d="M0 -9 l2.6 6 l6.4 .6 l-4.8 4.4 l1.4 6.4 l-5.6 -3.4 l-5.6 3.4 l1.4 -6.4 l-4.8 -4.4 l6.4 -.6z" fill="url(#gGold)" stroke="#6a4a0e" stroke-width="1.4"/>`;
  const anchor = `<g fill="none" stroke="#f2c94c" stroke-width="3.2" stroke-linecap="round"><circle cy="-10" r="3.6"/><path d="M0 -6 V13 M-7 0 H7 M-12 7 C-11 14 -4 16 0 13 C4 16 11 14 12 7"/></g>`;
  const crest = `<path d="M-11 -10 H11 V4 C11 11 4 15 0 17 C-4 15 -11 11 -11 4Z" fill="url(#gGold)" stroke="#6a4a0e" stroke-width="2"/><path d="M0 -6 V10 M-6 0 H6" stroke="#6a4a0e" stroke-width="2"/>`;
  const wings = `<path d="M0 0 C-14 -10 -30 -8 -42 2 C-30 4 -22 8 -12 14 C-24 12 -34 16 -40 22 C-24 24 -10 20 0 14Z M0 0 C14 -10 30 -8 42 2 C30 4 22 8 12 14 C24 12 34 16 40 22 C24 24 10 20 0 14Z" transform="scale(.7)" fill="url(#gMetal)" stroke="#5a636d" stroke-width="1.8"/><circle cy="4" r="7" fill="url(#gGold)" stroke="#6a4a0e" stroke-width="2"/>`;
  return `<g transform="translate(${cx} ${cy})" filter="url(#castS)"><circle r="15" fill="#1d2b4d" stroke="#e6b830" stroke-width="2.4" opacity="${b === 'anchor' ? 1 : 0}"/>${{ star, anchor, crest, wings }[b] || ''}</g>`; }
function headwear(c, shock = 0) { const hw = c.headwear || {}; const t = hw.type || 'none'; if (t === 'none') return ''; const hat = (inner) => `<g transform="translate(${14 * shock} ${-70 * shock}) rotate(${-11 * shock} 250 110)">${inner}</g>`; const badge = skullBadge(hw.badge, 250, 106); let s = '';
  const dome = (y0, w) => M(`<path d="M${250 - w} ${y0 + 80} C${250 - w + 2} ${y0 + 20} ${250 - w + 50} ${y0 - 2} 250 ${y0 - 2} C${250 + w - 50} ${y0 - 2} ${250 + w - 2} ${y0 + 20} ${250 + w} ${y0 + 80} C${250 + w - 30} ${y0 + 92} ${250 - w + 30} ${y0 + 92} ${250 - w} ${y0 + 80}Z" fill="url(#gHat)" ${O(shade(hw.color || '#222', -.8), 4)}/>`);
  if (t === 'peaked_cap') s = dome(30, 118) + M(`<path d="M126 96 C170 114 330 114 374 96 L374 124 C330 142 170 142 126 124Z" fill="url(#gHat)" ${O('#050810', 4)}/>`, { vol: 'volS', cast: 'castS' }) + `<path d="M134 106 C180 122 320 122 366 106" fill="none" stroke="url(#gGold)" stroke-width="4"/>` + M(`<path d="M150 128 C176 158 324 158 350 128 C330 170 170 170 150 128Z" fill="url(#gLeather)" ${O('#050507', 3.4)}/>`, { vol: 'volS', cast: 'castS' }) + badge;
  else if (t === 'helmet') s = M(`<path d="M120 124 C112 50 190 20 250 20 C310 20 388 50 380 124 C340 140 160 140 120 124Z" fill="url(#gHat)" ${O(shade(hw.color || '#3a4a2a', -.8), 4)}/>`) + `<path d="M126 124 C170 138 330 138 374 124" fill="none" stroke="${shade(hw.color || '#3a4a2a', -.5)}" stroke-width="10" stroke-linecap="round"/>` + badge;
  else if (t === 'hardhat') s = M(`<path d="M126 120 C120 50 190 22 250 22 C310 22 380 50 374 120 C330 136 170 136 126 120Z" fill="url(#gHat)" ${O('#5a4a10', 4)}/>`) + M(`<path d="M118 118 C170 142 330 142 382 118 L382 130 C330 154 170 154 118 130Z" fill="url(#gHat)" ${O('#5a4a10', 3.4)}/>`, { vol: 'volS', cast: 'castS' }) + `<path d="M250 24 V112" stroke="${shade(hw.color || '#e6b830', -.4)}" stroke-width="12"/>`;
  else if (t === 'beret') s = M(`<path d="M120 110 C100 70 160 40 250 38 C340 40 410 64 372 118 C330 128 170 128 120 110Z" fill="url(#gHat)" ${O(shade(hw.color || '#223', -.8), 4)}/>`) + `<circle cx="288" cy="44" r="7" fill="${shade(hw.color || '#223', -.3)}"/>` + badge;
  else if (t === 'songkok') s = M(`<path d="M146 112 L152 60 C170 48 330 48 348 60 L354 112 C310 124 190 124 146 112Z" fill="url(#gHat)" ${O('#000', 4)}/>`) + `<path d="M152 100 C200 110 300 110 348 100" fill="none" stroke="url(#gGold)" stroke-width="3.4"/>`;
  else if (t === 'fez') s = M(`<path d="M160 118 L176 50 C210 40 290 40 324 50 L340 118 C300 128 200 128 160 118Z" fill="url(#gHat)" ${O('#2a0508', 4)}/>`) + `<path d="M250 44 C270 30 290 40 292 80" stroke="url(#gGold)" stroke-width="6" fill="none" stroke-linecap="round"/><circle cx="292" cy="84" r="8" fill="url(#gGold)"/>`;
  else if (t === 'turban') s = M(`<path d="M118 118 C110 50 170 24 250 24 C330 24 390 50 382 118 C330 140 170 140 118 118Z" fill="url(#gHat)" ${O(shade(hw.color || '#eee', -.7), 4)}/>`) + `<g fill="none" stroke="${shade(hw.color || '#eee', -.35)}" stroke-width="5" opacity=".7"><path d="M130 100 C190 70 310 70 372 100"/><path d="M126 118 C190 92 312 92 376 118"/></g>` + badge;
  else if (t === 'headscarf') s = M(`<path d="M112 200 C84 100 150 56 250 54 C350 56 416 100 388 200 C388 250 372 290 350 330 L150 330 C128 290 112 250 112 200Z M170 160 C190 138 310 138 330 160 C346 210 330 276 250 292 C170 276 154 210 170 160Z" fill="url(#gHat)" fill-rule="evenodd" ${O(shade(hw.color || '#a02a4a', -.8), 3.6)}/>`);
  else if (t === 'crown') s = M(`<path d="M150 112 L150 52 L190 82 L218 36 L250 76 L282 36 L310 82 L350 52 L350 112 C300 124 200 124 150 112Z" fill="url(#gGold)" ${O('#6a4a0e', 4)}/>`) + `<g fill="#b02a3a" stroke="#000" stroke-width="1.5"><circle cx="218" cy="48" r="6"/><circle cx="250" cy="90" r="7"/><circle cx="282" cy="48" r="6"/></g>`;
  else if (t === 'bicorne') s = M(`<path d="M40 112 C62 74 150 44 250 44 C350 44 438 74 460 112 C430 140 340 132 250 132 C160 132 70 140 40 112Z" fill="url(#gHat)" ${O('#050408', 4)}/>`) + `<path d="M48 114 C90 134 160 130 250 130 C340 130 410 134 452 114" fill="none" stroke="url(#gGold)" stroke-width="5"/>` + badge;
  else if (t === 'fedora') s = M(`<path d="M148 104 C150 50 200 34 250 34 C300 34 350 50 352 104Z" fill="url(#gHat)" ${O('#000', 4)}/>`) + M(`<path d="M96 112 C140 96 360 96 404 112 C380 138 120 138 96 112Z" fill="url(#gHat)" ${O('#000', 4)}/>`, { vol: 'volS', cast: 'castS' }) + `<path d="M150 96 C200 108 300 108 350 96" fill="none" stroke="${shade(hw.accent || '#7a1f2a', -.1)}" stroke-width="10"/>`;
  else if (t === 'pith') s = M(`<path d="M132 118 C120 40 200 18 250 18 C300 18 380 40 368 118 Z" fill="url(#gHat)" ${O('#6a5a40', 4)}/>`) + M(`<path d="M96 120 C140 104 360 104 404 120 C380 146 120 146 96 120Z" fill="url(#gHat)" ${O('#6a5a40', 4)}/>`, { vol: 'volS', cast: 'castS' });
  return hat(s); }
function pose(c, P, state, cuff) {
  const p = state.pose || 'rest', o = { cuff, ruffle: false }; const A = (pts, extra) => chain(pts, { ...o, ...extra }); const g = c.garment || {};
  if (g.type === 'robe') { o.cuff = null; }
  if (p === 'point') return { back: A([[140, 352], [108, 420], [102, 468]]), front: A([[360, 352], [428, 322], [420, 246]], { point: true }) };
  if (p === 'cheer') return { back: A([[140, 352], [96, 316], [88, 238]]) + A([[360, 352], [404, 316], [412, 238]]), front: '' };
  if (p === 'salute') return { back: A([[140, 352], [108, 420], [102, 468]]), front: A([[360, 352], [440, 306], [396, 214]]) };
  if (p === 'clasp') return { back: '', front: A([[140, 352], [150, 430], [226, 470]]) + A([[360, 352], [350, 430], [274, 470]]) };
  if (p === 'think') return { back: A([[140, 352], [108, 420], [102, 468]]), front: A([[360, 352], [412, 396], [330, 330]]) };
  return { back: A([[140, 352], [108, 420], [102, 468]]) + A([[360, 352], [392, 420], [398, 468]]), front: '' };
}
const EXPR = { neutral: { mouth: 'neutral', tilt: -2, lift: 0 }, talk: { mouth: 'open', tilt: 0, lift: 2 }, smile: { mouth: 'smile', tilt: 0, lift: 2 }, grin: { mouth: 'grin', tilt: -3, lift: 3, sq: .35 }, angry: { mouth: 'open', tilt: -9, lift: 0 }, worried: { mouth: 'worry', tilt: 8, lift: 4, wide: true }, sad: { mouth: 'worry', tilt: 7, lift: 1 }, shock: { shock: 1 } };
function build(c, state) {
  const P = palette(c); L.setPal(P); const e = { ...(EXPR[state.expr || 'neutral'] || EXPR.neutral) }; const female = !!c.female; const shock = e.shock ? 1 : 0; const sh = e.shock;
  const g = c.garment || {}; const cuff = g.type === 'robe' || g.type === 'labcoat' ? stripCuff('url(#gShirt)', shade(g.color || '#888', -.3)) : stripCuff(g.type === 'civilian' ? 'url(#gCoat)' : 'url(#gCoat)', g.trim === 'none' ? '#222' : '#e6b830');
  const pz = pose(c, P, state, cuff); const shape = c.head || 'oval';
  let faceDraw = '';
  if (shock) { // jaw-drop
    const dd = 84; HEADS.dyn = `M122 190 C122 112 182 92 250 92 C318 92 378 112 378 190 C378 ${252 + dd * .8} 356 ${292 + dd} 326 ${304 + dd} C300 ${312 + dd} 200 ${312 + dd} 174 ${304 + dd} C144 ${292 + dd} 122 ${252 + dd * .8} 122 190Z`;
    const eR = 25, pr = 3.6; const bulge = (x) => `<g><ellipse cx="${x}" cy="198" rx="${eR}" ry="${eR * 1.1}" fill="#fff" ${O('#3a1e10', 2.8)}/><circle cx="${x}" cy="200" r="${pr}" fill="#1a0e08"/><circle cx="${x - 1.4}" cy="${198.6}" r="1.4" fill="#fff"/></g>`;
    const mTop = 270, mw = 44, mh = 122, mp = `M${250 - mw} ${mTop} Q250 ${mTop - 9} ${250 + mw} ${mTop} C${250 + mw + 12} ${mTop + mh * .55} ${250 + mw * .6} ${mTop + mh} 250 ${mTop + mh} C${250 - mw * .6} ${mTop + mh} ${250 - mw - 12} ${mTop + mh * .55} ${250 - mw} ${mTop}Z`;
    faceDraw = L.head('dyn', {}) + `<g clip-path="url(#hc)"><rect x="100" y="80" width="300" height="440" fill="#bfd9ee" opacity=".26"/></g>` + bulge(206) + bulge(294) + brow(206, 12, 30, -1, { w: 11, col: '#1d1410' }) + brow(294, 12, 30, 1, { w: 11, col: '#1d1410' }) + nose({ y: 230, rx: 17, ry: 13 }) +
      `<clipPath id="sm"><path d="${mp}"/></clipPath><path d="${mp}" fill="#2a0606" ${O('#7a3a2a', 5)}/><g clip-path="url(#sm)"><ellipse cx="250" cy="${mTop + mh - 22}" rx="34" ry="26" fill="#d8566a"/><ellipse cx="250" cy="${mTop + 34}" rx="6.5" ry="18" fill="#e87a86"/><rect x="${250 - mw - 4}" y="${mTop - 8}" width="${mw * 2 + 8}" height="22" fill="#fffaf0"/></g>`;
  } else {
    const fx = { ...e, lash: female }; faceDraw = L.head(shape, { blush: female ? '#ee7f78' : '#e8806a', blushA: female ? .42 : .3 }) + eye(206, fx) + eye(294, fx) + brow(206, e.tilt || 0, e.lift || 0, -1, { w: female ? 7.5 : (c.brows || 11), col: (c.hair && c.hair.color) || '#1a110e' }) + brow(294, e.tilt || 0, e.lift || 0, 1, { w: female ? 7.5 : (c.brows || 11), col: (c.hair && c.hair.color) || '#1a110e' }) + nose({ y: female ? 228 : 231, rx: female ? 14 : 18, ry: female ? 11 : 14 }) + mouth(e.mouth, female ? '#c63d4e' : '#c4604a', { y: (c.facial && c.facial.style && ['beard', 'goatee', 'mustache'].includes(c.facial.style)) ? 4 : -2 });
  }
  const ex = shock ? '' : eyewear(c); const sweat = shock ? `<g filter="url(#castS)"><path d="M96 140 C86 160 86 174 96 176 C107 174 106 160 96 140Z" fill="#9fe0ff" ${O('#2b6a8a', 2.4)}/><path d="M408 132 C398 152 398 166 408 168 C419 166 418 152 408 132Z" fill="#9fe0ff" ${O('#2b6a8a', 2.4)}/></g>` : '';
  const bgFx = shock ? Array.from({ length: 22 }, (_, i) => { const a = (-175 + i * 8.4) * Math.PI / 180, r1 = 190, r2 = r1 + 60 + (i % 2) * 14; return `<line x1="${250 + Math.cos(a) * r1}" y1="${190 + Math.sin(a) * r1}" x2="${250 + Math.cos(a) * r2}" y2="${190 + Math.sin(a) * r2}" stroke="#25345a" stroke-width="6" stroke-linecap="round" opacity=".5"/>`; }).join('') : '';
  const armsAfterHead = state.pose === 'think' ? pz.front : '';
  const svg = defs(P).replace('</defs>', metal + '</defs>') + floor() + bgFx + hairBack(c) + garment(c, P) + pz.back + `<ellipse cx="252" cy="330" rx="84" ry="20" fill="#0b0f18" opacity=".32" filter="url(#blur8)"/>` + faceDraw + facialHair(c) + ex + hairFront(c) + headwear(c, shock) + (state.pose !== 'think' ? pz.front : armsAfterHead) + sweat;
  return wrap(svg, 'none').replace('viewBox="0 0 500 640" width="1000" height="1280"', 'viewBox="0 -120 500 760" width="1000" height="1520"').replace(/<rect width="500" height="640" fill="none"\/>/, '').replace(/<rect width="500" height="640" filter="url\(#grain\)" opacity="\.55"\/>/, '');
}
module.exports = { build, EXPR, SKINS };
