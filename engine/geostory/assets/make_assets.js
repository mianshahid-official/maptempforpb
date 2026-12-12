// node make_assets.js  -> renders top-down vehicle sprites + props (transparent PNG) next to this file
const fs = require('fs'), path = require('path');
const NM = process.env.GEOSTORY_NODE_MODULES || path.resolve(__dirname, '../../../setup/node_modules');
const D = `<defs>
<linearGradient id="hullG" x1="0" x2="1"><stop offset="0" stop-color="#8d98a3"/><stop offset=".5" stop-color="#c4ccd4"/><stop offset="1" stop-color="#7a8590"/></linearGradient>
<linearGradient id="deckG" x1="0" x2="1"><stop offset="0" stop-color="#6c7680"/><stop offset=".5" stop-color="#8f9aa5"/><stop offset="1" stop-color="#626c76"/></linearGradient>
<linearGradient id="subG" x1="0" x2="1"><stop offset="0" stop-color="#2a323c"/><stop offset=".45" stop-color="#4a5562"/><stop offset="1" stop-color="#1a2028"/></linearGradient>
<linearGradient id="metalG" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stop-color="#fff"/><stop offset=".5" stop-color="#b8c2cc"/><stop offset="1" stop-color="#6c7782"/></linearGradient>
<filter id="sh"><feDropShadow dx="0" dy="0" stdDeviation="2" flood-color="#000" flood-opacity=".35"/></filter></defs>`;
const S = {};
S.warship = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 460" width="240" height="920">${D}
<path d="M60 4 C84 60 96 130 96 220 L96 410 Q96 452 60 456 Q24 452 24 410 L24 220 C24 130 36 60 60 4Z" fill="#46505a" stroke="#1a2026" stroke-width="3"/>
<path d="M60 18 C80 70 88 136 88 222 L88 408 Q88 444 60 448 Q32 444 32 408 L32 222 C32 136 40 70 60 18Z" fill="url(#deckG)" stroke="#2a323a" stroke-width="2"/>
<path d="M60 4 C84 60 96 130 96 220" fill="none" stroke="#e8eef3" stroke-width="3" opacity=".85"/><path d="M60 4 C36 60 24 130 24 220" fill="none" stroke="#e8eef3" stroke-width="3" opacity=".85"/>
<circle cx="60" cy="110" r="17" fill="url(#metalG)" stroke="#2a323a" stroke-width="2.5"/><rect x="55" y="62" width="10" height="52" rx="4" fill="#59636d" stroke="#232a30" stroke-width="2"/>
<rect x="38" y="170" width="44" height="78" rx="9" fill="#d5dbe1" stroke="#2a323a" stroke-width="2.5"/><rect x="44" y="180" width="32" height="16" rx="4" fill="#27384a"/><rect x="46" y="212" width="28" height="26" rx="5" fill="#aeb8c2" stroke="#2a323a" stroke-width="2"/>
<rect x="50" y="252" width="20" height="34" rx="7" fill="#3a444d" stroke="#1a2026" stroke-width="2"/><circle cx="60" cy="300" r="5" fill="#d33"/>
<rect x="40" y="318" width="40" height="78" rx="9" fill="#5b8a60" stroke="#2a323a" stroke-width="2.5"/><circle cx="60" cy="357" r="14" fill="none" stroke="#e9e6c8" stroke-width="3"/><path d="M60 345v24M48 357h24" stroke="#e9e6c8" stroke-width="3"/>
<circle cx="60" cy="418" r="12" fill="url(#metalG)" stroke="#2a323a" stroke-width="2.2"/><rect x="56" y="420" width="8" height="26" rx="3" fill="#59636d"/></svg>`;
S.carrier = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 190 560" width="285" height="840">${D}
<path d="M95 6 C130 60 148 140 150 240 L156 470 Q150 548 95 552 Q40 548 34 470 L40 240 C42 140 60 60 95 6Z" fill="#3e4850" stroke="#161b20" stroke-width="3"/>
<path d="M95 24 C122 76 136 150 138 244 L142 470 Q138 536 95 540 Q52 536 48 470 L52 244 C54 150 68 76 95 24Z" fill="#59636d" stroke="#22292f" stroke-width="2"/>
<path d="M95 70 L95 520" stroke="#e9e6c8" stroke-width="3" stroke-dasharray="14 10"/><path d="M62 330 L128 250" stroke="#e9e6c8" stroke-width="2.4" opacity=".8"/>
<rect x="118" y="226" width="24" height="110" rx="8" fill="#d5dbe1" stroke="#22292f" stroke-width="2.5"/><rect x="122" y="236" width="16" height="12" fill="#27384a"/><rect x="127" y="352" width="10" height="20" rx="4" fill="#3a444d"/>
<g fill="#b9c2cb" stroke="#22292f" stroke-width="1.6"><path d="M72 120 l10 -26 l10 26z"/><path d="M92 350 l9 -22 l9 22z"/><path d="M70 420 l9 -22 l9 22z"/></g><circle cx="95" cy="50" r="5" fill="#d33"/></svg>`;
S.sub = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 380" width="160" height="760">${D}
<path d="M40 4 C60 22 66 70 66 150 L66 300 C66 350 56 372 40 376 C24 372 14 350 14 300 L14 150 C14 70 20 22 40 4Z" fill="url(#subG)" stroke="#0b0f13" stroke-width="3"/>
<path d="M30 30 C28 80 28 200 30 330" stroke="#8fa0b0" stroke-width="3" opacity=".35" fill="none" stroke-linecap="round"/>
<path d="M30 168 C30 150 50 150 50 168 L50 238 C50 254 30 254 30 238Z" fill="#2c353f" stroke="#0b0f13" stroke-width="2.6"/><rect x="38" y="156" width="4" height="40" rx="2" fill="#5a6773"/><circle cx="40" cy="154" r="4" fill="#9fb2c4"/>
<path d="M14 250 l-14 18 l14 -4zM66 250 l14 18 l-14 -4z" fill="#1c232a" stroke="#0b0f13" stroke-width="2"/><path d="M40 360 l-18 14 M40 360 l18 14" stroke="#0b0f13" stroke-width="5" stroke-linecap="round"/></svg>`;
S.jet = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 220" width="300" height="330">${D}
<path d="M100 6 C108 30 110 70 110 110 L190 176 L190 192 L112 168 L110 204 L126 214 L126 220 L100 214 L74 220 L74 214 L90 204 L88 168 L10 192 L10 176 L90 110 C90 70 92 30 100 6Z" fill="url(#metalG)" stroke="#2a323a" stroke-width="3" filter="url(#sh)"/>
<path d="M100 14 C105 40 106 70 106 100" stroke="#fff" stroke-width="3" opacity=".7" fill="none"/><ellipse cx="100" cy="62" rx="9" ry="22" fill="#27384a" stroke="#161d24" stroke-width="2"/><ellipse cx="97" cy="54" rx="2.6" ry="9" fill="#9fc4e6" opacity=".7"/>
<circle cx="44" cy="180" r="9" fill="#74acdf" stroke="#fff" stroke-width="2"/><circle cx="156" cy="180" r="9" fill="#74acdf" stroke="#fff" stroke-width="2"/><circle cx="44" cy="180" r="3.6" fill="#fff"/><circle cx="156" cy="180" r="3.6" fill="#fff"/></svg>`;
S.missile = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 160" width="80" height="320">${D}
<path d="M20 2 C28 14 28 30 28 40 L28 126 L12 126 L12 40 C12 30 12 14 20 2Z" fill="#eef1f4" stroke="#2a323a" stroke-width="2.4"/><path d="M20 2 C28 14 28 30 28 40 L12 40 C12 30 12 14 20 2Z" fill="#c4352b"/><path d="M12 108 l-10 30 l12 -8zM28 108 l10 30 l-12 -8z" fill="#9aa6b1" stroke="#2a323a" stroke-width="2"/><rect x="14" y="126" width="12" height="16" fill="#59636d"/></svg>`;
S.boat = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 200" width="160" height="400">${D}
<path d="M40 4 C62 30 68 70 68 110 L68 186 L12 186 L12 110 C12 70 18 30 40 4Z" fill="#59684a" stroke="#1d241a" stroke-width="3"/><path d="M40 20 C56 44 60 76 60 112 L60 176 L20 176 L20 112 C20 76 24 44 40 20Z" fill="#7d8c6a" stroke="#2a3322" stroke-width="2"/><rect x="24" y="150" width="32" height="34" rx="4" fill="#3c4a30"/></svg>`;
S.crate = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="200" height="200"><defs><linearGradient id="c" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#c8935a"/><stop offset="1" stop-color="#8a5a30"/></linearGradient></defs><rect x="8" y="12" width="84" height="80" rx="6" fill="url(#c)" stroke="#4a2c14" stroke-width="5"/><path d="M8 12 L92 92 M92 12 L8 92" stroke="#5a3820" stroke-width="5"/><rect x="8" y="12" width="84" height="80" rx="6" fill="none" stroke="#e4b27a" stroke-width="2" opacity=".6"/></svg>`;
S.ballotbox = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 200" width="320" height="400"><defs><linearGradient id="b" x1="0" x2="1"><stop offset="0" stop-color="#f2f4f6"/><stop offset=".5" stop-color="#d4dae0"/><stop offset="1" stop-color="#9aa4ae"/></linearGradient></defs>
<ellipse cx="80" cy="186" rx="64" ry="9" fill="#000" opacity=".28"/><rect x="18" y="56" width="124" height="126" rx="10" fill="url(#b)" stroke="#2a323a" stroke-width="5"/><rect x="18" y="56" width="124" height="22" rx="8" fill="#2f6fcf" stroke="#2a323a" stroke-width="4"/><rect x="50" y="64" width="60" height="7" rx="3.5" fill="#0a1a33"/><circle cx="80" cy="130" r="22" fill="none" stroke="#2f6fcf" stroke-width="5"/><path d="M68 130 l9 9 l16 -18" stroke="#2f6fcf" stroke-width="6" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
S.ballot = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 60 80" width="120" height="160"><rect x="4" y="4" width="52" height="72" rx="4" fill="#fff" stroke="#2a323a" stroke-width="3"/><rect x="12" y="14" width="36" height="8" fill="#2f6fcf"/><path d="M12 34h36M12 44h36M12 54h24" stroke="#9aa4ae" stroke-width="3"/></svg>`;
S.sheep_walk = fs.readFileSync(path.join(__dirname, 'sheep.svg'), 'utf8');
(async () => {
  const { chromium } = require(path.join(NM, 'playwright')); let exe = process.env.CHROME_PATH; if (!exe && fs.existsSync('/opt/pw-browsers')) { const d = fs.readdirSync('/opt/pw-browsers').find(x => /^chromium-\d+/.test(x)); if (d) exe = ['chrome-linux64/chrome', 'chrome-linux/chrome'].map(x => path.join('/opt/pw-browsers', d, x)).find(fs.existsSync); }
  const b = await chromium.launch({ executablePath: exe, args: ['--no-sandbox'] }); const p = await b.newPage({ viewport: { width: 700, height: 1000 } });
  for (const [k, svg] of Object.entries(S)) { if (!svg) continue; await p.setContent('<body style="margin:0;background:transparent">' + svg + '</body>'); const el = await p.$('svg'); await el.screenshot({ path: path.join(__dirname, k + '.png'), omitBackground: true }); console.log('asset', k); }
  await b.close();
})();
