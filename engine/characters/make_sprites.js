// usage: node make_sprites.js spec.json outdir   -> outdir/<id>/<state>.png (transparent, 1000x1280) + sheet.png contact sheet
const fs = require('fs'), path = require('path'); const B = require('./builder.js');
const NM = process.env.GEOSTORY_NODE_MODULES || path.resolve(__dirname, '../../setup/node_modules');
const DEFAULT_STATES = [{ name: 'idle', pose: 'rest', expr: 'neutral' }, { name: 'talk', pose: 'rest', expr: 'talk' }, { name: 'smile', pose: 'rest', expr: 'smile' }, { name: 'angry', pose: 'rest', expr: 'angry' }, { name: 'worried', pose: 'rest', expr: 'worried' }, { name: 'shock', pose: 'cheer', expr: 'shock' }, { name: 'point', pose: 'point', expr: 'talk' }, { name: 'cheer', pose: 'cheer', expr: 'grin' }, { name: 'think', pose: 'think', expr: 'neutral' }, { name: 'salute', pose: 'salute', expr: 'smile' }, { name: 'clasp', pose: 'clasp', expr: 'neutral' }, { name: 'hands_up', pose: 'cheer', expr: 'worried' }, { name: 'march', pose: 'rest', expr: 'talk' }];
(async () => {
  const { chromium } = require(path.join(NM, 'playwright')); const spec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), out = process.argv[3]; const states = spec.states || DEFAULT_STATES;
  const exeDir = '/opt/pw-browsers'; let exe = process.env.CHROME_PATH; if (!exe && fs.existsSync(exeDir)) { const d = fs.readdirSync(exeDir).find(x => /^chromium-\d+/.test(x)); if (d) exe = ['chrome-linux64/chrome', 'chrome-linux/chrome'].map(x => path.join(exeDir, d, x)).find(fs.existsSync); }
  const browser = await chromium.launch({ executablePath: exe, args: ['--no-sandbox'] }); const page = await browser.newPage({ viewport: { width: 1000, height: 1520 } });
  for (const c of spec.characters) { const dir = path.join(out, c.id); fs.mkdirSync(dir, { recursive: true });
    for (const st of (c.states || states)) { const svg = B.build(c, st); fs.writeFileSync(path.join(dir, st.name + '.svg'), svg); await page.setContent('<body style="margin:0;background:transparent">' + svg + '</body>'); await page.screenshot({ path: path.join(dir, st.name + '.png'), omitBackground: true }); }
    console.log('character', c.id, 'states', (c.states || states).length); }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
