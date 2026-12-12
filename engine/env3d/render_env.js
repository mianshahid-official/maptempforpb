// usage: node render_env.js spec.json outdir   -> outdir/<view>_bg.png, <view>_fg.png (if any), <view>_anchors.json
const fs = require('fs'), path = require('path'), http = require('http');
const ROOT = path.resolve(__dirname, '../..'), NM = process.env.GEOSTORY_NODE_MODULES || path.join(ROOT, 'setup/node_modules');
const mime = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.html': 'text/html', '.json': 'application/json' };
const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); let f = u.startsWith('/node_modules/') ? path.join(NM, u.slice(14)) : path.join(ROOT, u); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, { 'Content-Type': mime[path.extname(f)] || 'application/octet-stream' }); r.end(d); } }); });
(async () => {
  const { chromium } = require(path.join(NM, 'playwright'));
  const spec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), out = process.argv[3]; fs.mkdirSync(out, { recursive: true });
  await new Promise(r => srv.listen(0, r)); const port = srv.address().port;
  const exe = (() => { try { const b = '/opt/pw-browsers'; const d = fs.readdirSync(b).find(x => x.startsWith('chromium-') ); return d ? (['chrome-linux64/chrome','chrome-linux/chrome'].map(x=>path.join(b,d,x)).find(fs.existsSync)) : undefined; } catch { return undefined; } })();
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || (exe && fs.existsSync(exe) ? exe : undefined), args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'] });
  const page = await browser.newPage({ viewport: { width: 800, height: 600 } }); page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') console.log('[page]', m.text()); }); page.on('pageerror', e => console.log('[pageerror]', e.message));
  await page.goto(`http://localhost:${port}/engine/env3d/page.html`); await page.waitForFunction('window.envReady===true', null, { timeout: 60000 });
  const res = await page.evaluate(s => window.renderSpec(s), spec);
  for (const v of res.views) { fs.writeFileSync(path.join(out, v.name + '_bg.png'), Buffer.from(v.bg.split(',')[1], 'base64')); if (v.fg) fs.writeFileSync(path.join(out, v.name + '_fg.png'), Buffer.from(v.fg.split(',')[1], 'base64')); fs.writeFileSync(path.join(out, v.name + '_anchors.json'), JSON.stringify({ width: v.width, height: v.height, anchors: v.anchors })); console.log('view', v.name, 'ok'); }
  await browser.close(); srv.close();
})().catch(e => { console.error(e); process.exit(1); });
