// lib.js - shared peg-doll rig (same face grid + same lighting for every character)
// Grid (viewBox 500x640): axis x=250 | brow y=168 | eyes y=198 @ x=206/294 | nose 205-240 | mouth y=278 | chin y=308
const FILTERS = require('./filters.js');
const LG = (id, c) => `<linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${c[0]}"/><stop offset=".55" stop-color="${c[1]}"/><stop offset="1" stop-color="${c[2]}"/></linearGradient>`;
const RG = (id, c) => `<radialGradient id="${id}" cx="36%" cy="28%" r="80%">${c.map((x, i) => `<stop offset="${[0, .45, .85, 1][i] ?? 1}" stop-color="${x}"/>`).join('')}</radialGradient>`;
const O = (c, w = 3.6) => `stroke="${c}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round"`;
let PAL = null;
const defs = (pal) => { PAL = pal; return `<defs>${LG('gCoat', pal.coat)}${LG('gShirt', pal.shirt)}${LG('gVest', pal.vest)}${LG('gHat', pal.hat)}${LG('gGold', pal.gold)}${LG('gLeather', pal.leather)}${LG('gSash', pal.sash)}${LG('gBeard', pal.facial)}${LG('gHair', pal.hair)}${LG('gAccent', pal.accent || pal.gold)}
${RG('gSkin', pal.skin)}${RG('gHand', pal.hand)}<radialGradient id="gEye" cx="40%" cy="30%" r="80%"><stop offset="0" stop-color="#3d3028"/><stop offset="1" stop-color="#050303"/></radialGradient>
${FILTERS}</defs>`; };
const wrap = (inner, bg) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 640" width="1000" height="1280"><rect width="500" height="640" fill="${bg || '#c9b79a'}"/>${inner}<rect width="500" height="640" filter="url(#grain)" opacity=".55"/></svg>`;
const floor = () => `<ellipse cx="250" cy="604" rx="205" ry="24" fill="#2a170a" opacity=".42" filter="url(#blur8)"/><ellipse cx="250" cy="598" rx="150" ry="12" fill="#1a0d05" opacity=".35" filter="url(#blur4)"/>`;
// fx = 3-layer material: cast shadow > cloth texture > bevel volume
const M = (inner, o = {}) => { let s = `<g filter="url(#${o.vol || 'vol'})">${inner}</g>`; if (o.cloth !== false) s = `<g filter="url(#cloth)">${s}</g>`; return `<g filter="url(#${o.cast || 'cast'})">${s}</g>`; };
const limb = (x1, y1, x2, y2, w, fill, ol) => `<g filter="url(#cast)"><g filter="url(#volS)"><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${ol}" stroke-width="${w + 7}" stroke-linecap="round"/><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${fill}" stroke-width="${w}" stroke-linecap="round"/></g></g>`;
const hand = (x, y, r = 17, point = null) => `<g filter="url(#castS)"><g filter="url(#volS)">${point ? `<line x1="${x}" y1="${y}" x2="${point[0]}" y2="${point[1]}" stroke="${PAL.skinOl}" stroke-width="15" stroke-linecap="round"/><line x1="${x}" y1="${y}" x2="${point[0]}" y2="${point[1]}" stroke="url(#gHand)" stroke-width="9" stroke-linecap="round"/>` : ''}<circle cx="${x}" cy="${y}" r="${r}" fill="url(#gHand)" ${O(PAL.skinOl, 3)}/><path d="M${x - r * .1} ${y - r * .2} q${r * .55} ${r * .05} ${r * .5} ${r * .6}" fill="none" stroke="#7a4524" stroke-width="2" stroke-linecap="round" opacity=".55"/><ellipse cx="${x - r * .35}" cy="${y - r * .4}" rx="${r * .28}" ry="${r * .16}" fill="#fff" opacity=".4"/></g></g>`;
const ruffle = (x, y, ang, fill = 'url(#gShirt)') => `<g transform="translate(${x} ${y}) rotate(${ang})" filter="url(#castS)"><path d="M-27 -3 q5 14 10 0 q5 14 10 0 q5 14 10 0 q5 14 10 0 q5 14 9 0 l0 -8 l-49 0z" fill="${fill}" ${O('#8c7b55', 2.4)}/></g>`;
// cuffFn(x1,y1,x2,y2) custom cuff per character
const chain = (pts, o = {}) => { let s = '';
  const fill = o.fill || 'url(#gCoat)', ol = o.ol || PAL.coatOl;
  for (let k = 0; k < pts.length - 1; k++) s += limb(pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1], k === pts.length - 2 ? 40 : 44, fill, ol);
  const a = pts[pts.length - 2], b = pts[pts.length - 1]; const dx = b[0] - a[0], dy = b[1] - a[1], n = Math.hypot(dx, dy), ux = dx / n, uy = dy / n;
  const P = (t) => [a[0] + dx * t, a[1] + dy * t]; const c1 = P(.55), c2 = P(.86);
  if (o.cuff) s += o.cuff(c1[0], c1[1], c2[0], c2[1]);
  if (o.ruffle !== false) s += ruffle(b[0] + ux * 6, b[1] + uy * 6, Math.atan2(dy, dx) * 180 / Math.PI - 90, o.ruffleFill);
  const h = [b[0] + ux * 26, b[1] + uy * 26]; if (!o.noHand) s += hand(h[0], h[1], 16, o.point ? [h[0] + ux * 30, h[1] + uy * 30] : null);
  return s; };
const stripCuff = (fill, trim, w = 46) => (x1, y1, x2, y2) => `<g filter="url(#castS)"><g filter="url(#volS)"><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#222" stroke-width="${w + 14}" stroke-linecap="round"/><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${trim}" stroke-width="${w + 8}" stroke-linecap="round"/><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${fill}" stroke-width="${w}" stroke-linecap="round"/></g></g>`;
// ---------- face ----------
const eye = (x, p = {}) => { const ry = 13 * (p.wide ? 1.18 : 1) * (1 - (p.sq || 0) * .45), rx = 11 * (p.wide ? 1.1 : 1);
  if (p.closed) return `<path d="M${x - 14} 202 Q${x} ${186} ${x + 14} 202" fill="none" stroke="#1a0a05" stroke-width="5" stroke-linecap="round"/>`;
  return `<g><ellipse cx="${x}" cy="200" rx="${rx}" ry="${ry}" fill="url(#gEye)" ${O('#0a0505', 2)}/><ellipse cx="${x - 3.5}" cy="${200 - ry * .35}" rx="4.2" ry="${ry * .3}" fill="#fff" opacity=".95"/><circle cx="${x + 4}" cy="${200 + ry * .35}" r="2" fill="#fff" opacity=".7"/><path d="M${x - 14} ${200 - ry * .65} Q${x} ${200 - ry * 1.05} ${x + 14} ${200 - ry * .65}" fill="none" stroke="#3a1e10" stroke-width="3" stroke-linecap="round"/>${p.lash ? `<path d="M${x + 12} ${200 - ry * .6} l9 -7 M${x + 14} ${200 - ry * .3} l10 -3 M${x - 12} ${200 - ry * .6} l-9 -7 M${x - 14} ${200 - ry * .3} l-10 -3" stroke="#1a0a05" stroke-width="2.8" stroke-linecap="round" fill="none"/>` : ''}</g>`; };
const brow = (x, tilt, lift, side, o = {}) => { const y = 168 - lift, dx = 22, inner = -side * dx, outer = side * dx, w = o.w || 10.5, col = o.col || '#150d09';
  return `<g filter="url(#castS)"><path d="M${x + outer} ${y + 2 + tilt * .2} Q${x} ${y - 9} ${x + inner} ${y - tilt * .9}" fill="none" stroke="${col}" stroke-width="${w}" stroke-linecap="round"/></g>`; };
const nose = (o = {}) => `<g filter="url(#blur2)" opacity=".5"><path d="M240 204 Q236 230 232 240" stroke="#7a4524" stroke-width="5" fill="none" stroke-linecap="round"/></g><g filter="url(#castS)"><g filter="url(#volS)"><ellipse cx="250" cy="${o.y || 231}" rx="${o.rx || 18}" ry="${o.ry || 14}" fill="url(#gHand)" ${O(PAL.skinOl, 2.6)}/></g></g><ellipse cx="243" cy="${(o.y || 231) - 5}" rx="5" ry="3.4" fill="#fff" opacity=".5"/><ellipse cx="242" cy="${(o.y || 231) + 10}" rx="3.6" ry="2.2" fill="#4a230f" opacity=".7"/><ellipse cx="258" cy="${(o.y || 231) + 10}" rx="3.6" ry="2.2" fill="#4a230f" opacity=".7"/>`;
const mouth = (kind, lip = '#c4604a', o = {}) => { const y = o.y || 0;
  const g = (inner) => `<g transform="translate(0 ${y})">${inner}</g>`;
  if (kind === 'neutral') return g(`<path d="M228 280 Q250 289 272 280 Q250 276 228 280Z" fill="${lip}" ${O('#3a120c', 2.6)}/><path d="M234 285 Q250 291 266 285" fill="none" stroke="#fff" stroke-width="2.2" opacity=".5" stroke-linecap="round"/>`);
  if (kind === 'smile') return g(`<path d="M220 272 Q250 292 280 272 Q252 286 220 272Z" fill="#2a0707" ${O('#2a0a0a', 3)}/><path d="M224 273 Q250 289 276 273 Q250 279 224 273Z" fill="#fffaf0"/><path d="M226 276 Q250 300 274 276 Q250 292 226 276Z" fill="${lip}" ${O('#3a120c', 2)}/>`);
  if (kind === 'grin') return g(`<path d="M214 272 Q250 268 286 272 Q284 304 250 306 Q216 304 214 272Z" fill="#2a0707" ${O('#12080a', 3)}/><clipPath id="cm"><path d="M214 272 Q250 268 286 272 Q284 304 250 306 Q216 304 214 272Z"/></clipPath><g clip-path="url(#cm)"><rect x="210" y="268" width="80" height="17" fill="#fffaf0"/><line x1="235" y1="268" x2="235" y2="285" stroke="#bda47c" stroke-width="1.5"/><line x1="265" y1="268" x2="265" y2="285" stroke="#bda47c" stroke-width="1.5"/><ellipse cx="250" cy="304" rx="22" ry="12" fill="#d8566a"/></g>`);
  if (kind === 'open') return g(`<path d="M222 270 Q250 266 278 270 Q290 304 250 314 Q210 304 222 270Z" fill="#2a0707" ${O('#12080a', 3)}/><clipPath id="co"><path d="M222 270 Q250 266 278 270 Q290 304 250 314 Q210 304 222 270Z"/></clipPath><g clip-path="url(#co)"><rect x="215" y="266" width="70" height="13" fill="#fffaf0"/><ellipse cx="250" cy="312" rx="24" ry="16" fill="#d8566a"/></g>`);
  if (kind === 'kiss') return g(`<ellipse cx="250" cy="284" rx="10" ry="8" fill="${lip}" ${O('#3a120c', 2.6)}/><ellipse cx="247" cy="281" rx="4" ry="2" fill="#fff" opacity=".6"/>`);
};
// head shapes (all keep eye/nose/mouth on the same grid)
const HEADS = {
  round: 'M114 190 C114 108 176 90 250 90 C324 90 386 108 386 190 C386 266 330 310 250 310 C170 310 114 266 114 190Z',
  oval: 'M126 190 C126 112 184 92 250 92 C316 92 374 112 374 190 C374 260 322 308 250 308 C178 308 126 260 126 190Z',
  square: 'M122 190 C122 112 182 92 250 92 C318 92 378 112 378 190 C378 252 356 292 326 304 C300 312 200 312 174 304 C144 292 122 252 122 190Z',
};
const head = (shape, o = {}) => { const d = HEADS[shape], hx = shape === 'round' ? 114 : 122; const ex = shape === 'round' ? [118, 382] : [124, 376];
  return `<g filter="url(#castS)"><g filter="url(#volS)"><ellipse cx="${ex[0]}" cy="208" rx="15" ry="28" fill="url(#gHand)" ${O(PAL.skinOl, 3.4)}/><ellipse cx="${ex[1]}" cy="208" rx="15" ry="28" fill="url(#gHand)" ${O(PAL.skinOl, 3.4)}/></g></g>
<clipPath id="hc"><path d="${d}"/></clipPath>
<g filter="url(#cast)"><g filter="url(#vol)"><path d="${d}" fill="url(#gSkin)" ${O(PAL.skinOl, 4)}/></g></g>
<g clip-path="url(#hc)"><ellipse cx="196" cy="234" rx="26" ry="17" fill="${o.blush || '#e8806a'}" opacity="${o.blushA ?? .38}" filter="url(#blur8)"/><ellipse cx="304" cy="234" rx="26" ry="17" fill="${o.blush || '#e8806a'}" opacity="${o.blushA ?? .38}" filter="url(#blur8)"/>
<ellipse cx="206" cy="199" rx="34" ry="28" fill="#6a3a1c" opacity=".2" filter="url(#blur8)"/><ellipse cx="294" cy="199" rx="34" ry="28" fill="#6a3a1c" opacity=".2" filter="url(#blur8)"/>
<ellipse cx="170" cy="150" rx="54" ry="26" fill="#fff0d6" opacity=".26" filter="url(#blur8)"/><ellipse cx="250" cy="${o.shadowY || 150}" rx="130" ry="22" fill="#1a0a05" opacity="${o.shadowA ?? .34}" filter="url(#blur8)"/></g>`; };
const sparkle = (x, y, s = 1) => `<path transform="translate(${x} ${y}) scale(${s})" d="M0 -9 l2.6 6.4 l6.4 2.6 l-6.4 2.6 l-2.6 6.4 l-2.6 -6.4 l-6.4 -2.6 l6.4 -2.6z" fill="#fff" opacity=".92"/>`;
module.exports = { setPal: (p) => { PAL = p; }, defs, wrap, floor, M, O, limb, hand, ruffle, chain, stripCuff, eye, brow, nose, mouth, head, HEADS, sparkle, getPal: () => PAL };
