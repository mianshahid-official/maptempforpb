const fs=require('fs'),path=require('path');const NM=path.resolve(__dirname,'../../../setup/node_modules');
const D=`<defs>
<linearGradient id="gB" x1="0" x2="1"><stop offset="0" stop-color="#55606b"/><stop offset=".5" stop-color="#8d99a5"/><stop offset="1" stop-color="#4a545e"/></linearGradient>
<linearGradient id="hullN" x1="0" x2="1"><stop offset="0" stop-color="#16294a"/><stop offset=".5" stop-color="#27456f"/><stop offset="1" stop-color="#14263f"/></linearGradient>
<linearGradient id="wood" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#c79a63"/><stop offset="1" stop-color="#8a5c32"/></linearGradient>
<filter id="sh"><feDropShadow dx="0" dy="0" stdDeviation="2" flood-color="#000" flood-opacity=".3"/></filter></defs>`;
const S={};
S.heli=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 300" width="240" height="600">${D}
<rect x="57" y="150" width="6" height="140" rx="3" fill="#3f4852" stroke="#1b2128" stroke-width="2"/><path d="M52 276 L68 276 L66 294 L54 294Z" fill="#59636d" stroke="#1b2128" stroke-width="2"/><circle cx="60" cy="284" r="9" fill="none" stroke="#c9d1d8" stroke-width="2" opacity=".5"/>
<path d="M60 6 C90 8 98 44 98 96 C98 140 86 176 74 196 L46 196 C34 176 22 140 22 96 C22 44 30 8 60 6Z" fill="url(#gB)" stroke="#1b2128" stroke-width="3" filter="url(#sh)"/>
<path d="M60 14 C80 18 86 46 86 70 L34 70 C34 46 40 18 60 14Z" fill="#27384a" stroke="#141a21" stroke-width="2.4"/><path d="M42 26 C50 20 60 19 68 21" stroke="#a9cbe8" stroke-width="3" fill="none" opacity=".7" stroke-linecap="round"/>
<rect x="44" y="104" width="32" height="56" rx="8" fill="#6b7782" stroke="#1b2128" stroke-width="2.2"/><path d="M60 80 L60 196" stroke="#cfd6dd" stroke-width="2" opacity=".4"/>
<rect x="12" y="62" width="9" height="104" rx="4" fill="#2a3139" stroke="#12171c" stroke-width="2"/><rect x="99" y="62" width="9" height="104" rx="4" fill="#2a3139" stroke="#12171c" stroke-width="2"/>
<circle cx="60" cy="118" r="9" fill="#3b444d" stroke="#12171c" stroke-width="2"/><circle cx="60" cy="42" r="3" fill="#e8d96a"/></svg>`;
S.trawler=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 330" width="200" height="660">${D}
<path d="M50 4 C76 40 86 100 86 170 L86 292 Q86 322 50 326 Q14 322 14 292 L14 170 C14 100 24 40 50 4Z" fill="url(#hullN)" stroke="#0a1220" stroke-width="3" filter="url(#sh)"/>
<path d="M50 22 C70 54 78 106 78 172 L78 292 Q78 314 50 318 Q22 314 22 292 L22 172 C22 106 30 54 50 22Z" fill="#9a8f7e" stroke="#2a2a2a" stroke-width="2"/>
<path d="M50 4 C76 40 86 100 86 170" fill="none" stroke="#c8352c" stroke-width="3.2"/><path d="M50 4 C24 40 14 100 14 170" fill="none" stroke="#c8352c" stroke-width="3.2"/>
<rect x="28" y="84" width="44" height="64" rx="8" fill="#f1f3f5" stroke="#2a323a" stroke-width="2.6"/><rect x="33" y="92" width="34" height="14" rx="3" fill="#27384a"/><rect x="36" y="118" width="28" height="22" rx="5" fill="#d4d9de" stroke="#2a323a" stroke-width="2"/>
<rect x="46" y="154" width="8" height="40" rx="3" fill="#59636d" stroke="#232a30" stroke-width="2"/><circle cx="50" cy="156" r="4" fill="#c8352c"/>
<rect x="30" y="206" width="40" height="40" rx="6" fill="#d77a2a" stroke="#2a323a" stroke-width="2"/><path d="M34 214h32M34 224h32M34 234h32" stroke="#8a4a14" stroke-width="2"/>
<path d="M26 262 L74 262 M26 262 L26 300 M74 262 L74 300" stroke="#e0e3e6" stroke-width="4" fill="none" stroke-linecap="round"/><rect x="36" y="268" width="28" height="22" rx="4" fill="#c8352c" stroke="#2a323a" stroke-width="2"/></svg>`;
S.pod=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 170 150" width="340" height="300">${D}
<ellipse cx="85" cy="140" rx="70" ry="8" fill="#000" opacity=".28"/>
<path d="M20 52 L150 52 L150 132 L20 132Z" fill="url(#wood)" stroke="#3a2412" stroke-width="3.5"/>
<g stroke="#4a2e16" stroke-width="2" opacity=".75"><path d="M20 70h130M20 88h130M20 106h130M20 122h130"/><path d="M50 52v80M92 52v80M124 52v80" opacity=".45"/></g>
<path d="M14 54 L34 22 L136 22 L156 54Z" fill="#d97a2c" stroke="#3a2412" stroke-width="3"/><path d="M40 28 L130 28" stroke="#f2b46a" stroke-width="3" opacity=".6"/>
<rect x="64" y="72" width="40" height="52" rx="3" fill="#6f4a26" stroke="#3a2412" stroke-width="3"/><circle cx="96" cy="100" r="3.5" fill="#d8c27a"/><circle cx="130" cy="76" r="9" fill="#27384a" stroke="#3a2412" stroke-width="3"/><circle cx="127" cy="73" r="2.4" fill="#cfe4f6" opacity=".8"/>
<path d="M20 52 L150 52 M20 100 L150 100" stroke="#14171b" stroke-width="3.5" opacity=".75"/></svg>`;
S.plaque=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="200" height="200"><defs><linearGradient id="br" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#e6c668"/><stop offset=".5" stop-color="#b98c2c"/><stop offset="1" stop-color="#7a5714"/></linearGradient></defs><rect x="14" y="20" width="72" height="60" rx="5" fill="url(#br)" stroke="#4a360d" stroke-width="3.5"/><rect x="22" y="28" width="56" height="44" rx="3" fill="none" stroke="#f5e2a0" stroke-width="2" opacity=".7"/><g stroke="#4a360d" stroke-width="3" stroke-linecap="round" opacity=".8"><path d="M30 42h40M30 52h40M36 62h28"/></g><circle cx="20" cy="26" r="2.4" fill="#4a360d"/><circle cx="80" cy="26" r="2.4" fill="#4a360d"/><circle cx="20" cy="74" r="2.4" fill="#4a360d"/><circle cx="80" cy="74" r="2.4" fill="#4a360d"/></svg>`;
(async()=>{const{chromium}=require(path.join(NM,'playwright'));let exe=process.env.CHROME_PATH;if(!exe&&fs.existsSync('/opt/pw-browsers')){const d=fs.readdirSync('/opt/pw-browsers').find(x=>/^chromium-\d+/.test(x));if(d)exe=['chrome-linux64/chrome','chrome-linux/chrome'].map(s=>path.join('/opt/pw-browsers',d,s)).find(fs.existsSync);}
const b=await chromium.launch({executablePath:exe,args:['--no-sandbox']});const p=await b.newPage({viewport:{width:700,height:1000}});
for(const[k,svg]of Object.entries(S)){await p.setContent('<body style="margin:0;background:transparent">'+svg+'</body>');const el=await p.$('svg');await el.screenshot({path:path.join(__dirname,k+'.png'),omitBackground:true});console.log(k);}
await b.close();})();
