// node make_geojson.js  -> engine/geo/data/{countries,land}.geojson (from npm world-atlas 10m TopoJSON; public-domain Natural Earth)
const fs = require('fs'), path = require('path'); const NM = process.env.GEOSTORY_NODE_MODULES || path.resolve(__dirname, '../../setup/node_modules');
const tc = require(path.join(NM, 'topojson-client')); const out = path.resolve(__dirname, 'data'); fs.mkdirSync(out, { recursive: true });
const c = JSON.parse(fs.readFileSync(path.join(NM, 'world-atlas/countries-10m.json'))); const l = JSON.parse(fs.readFileSync(path.join(NM, 'world-atlas/land-10m.json')));
fs.writeFileSync(path.join(out, 'countries.geojson'), JSON.stringify(tc.feature(c, c.objects.countries)));
fs.writeFileSync(path.join(out, 'land.geojson'), JSON.stringify(tc.feature(l, l.objects.land)));
fs.writeFileSync(path.join(out, 'borders.geojson'), JSON.stringify(tc.mesh(c, c.objects.countries, (a, b) => a !== b)));
console.log('geojson ok');
