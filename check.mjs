// Usage: node check.mjs <lang> [screenshot folder]
// Opens every page of site/<lang>/ in headless Edge, reports problems by page id only (no story text).
import {spawn} from 'node:child_process';import http from 'node:http';import fs from 'node:fs';import path from 'node:path';import os from 'node:os';
const lang=process.argv[2]||'en',root=path.resolve(import.meta.dirname,'site',lang),shots=process.argv[3];
const types={'.html':'text/html','.js':'text/javascript','.json':'application/json','.css':'text/css','.webp':'image/webp','.svg':'image/svg+xml'};
const srv=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]).replace(/\/$/,'/index.html'));fs.readFile(f,(e,d)=>{r.writeHead(e?404:200,{'content-type':types[path.extname(f)]||'text/plain'});r.end(d)})}).listen(0);
const dbg=9300+Math.floor(Math.random()*600);
const prof=fs.mkdtempSync(path.join(os.tmpdir(),'edge-'));
const edge=spawn('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',['--headless=new','--disable-gpu','--remote-debugging-port='+dbg,'--user-data-dir='+prof,'about:blank'],{stdio:'ignore'});
const wait=ms=>new Promise(r=>setTimeout(r,ms));let t;for(let i=0;i<40&&!t;i++){await wait(300);try{t=(await(await fetch('http://127.0.0.1:'+dbg+'/json')).json()).find(x=>x.type==='page')}catch{}}
const ws=new WebSocket(t.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);let n=0;const pend={};const errs=[];
ws.onmessage=m=>{const d=JSON.parse(m.data);if(d.id)pend[d.id]?.(d.result);else if(d.method==='Runtime.exceptionThrown')errs.push('exception: '+(d.params.exceptionDetails.exception?.description||d.params.exceptionDetails.text).slice(0,300));else if(d.method==='Network.responseReceived'&&d.params.response.status>=400)errs.push('HTTP '+d.params.response.status+' '+d.params.response.url)};
const cmd=(method,params={})=>new Promise(r=>{const id=++n;pend[id]=r;ws.send(JSON.stringify({id,method,params}))});
const ev=async x=>(await cmd('Runtime.evaluate',{expression:x,awaitPromise:true,returnByValue:true})).result?.value;
await cmd('Runtime.enable');await cmd('Network.enable');await cmd('Page.enable');
const size=(w,h,m)=>cmd('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:1,mobile:m});
const shot=async(name,full)=>{if(!shots)return;const r=await cmd('Page.captureScreenshot',{format:'png',captureBeyondViewport:!!full});fs.writeFileSync(path.join(shots,name+'.png'),Buffer.from(r.data,'base64'))};
await size(1400,900,false);await cmd('Page.navigate',{url:`http://localhost:${srv.address().port}/`});await wait(2500);await shot('home',false);
const routes=JSON.parse(fs.readFileSync(root+'/routes.json'));let bad=0,count=0;
const JA=lang==='ja'?'/[^\\s\\S]/g':lang.startsWith('zh')?'/[\\u3041-\\u3096\\u30a1-\\u30fa\\u30fc]+/g':'/[\\u3041-\\u3096\\u30a1-\\u30fa\\u30fc\\u4e00-\\u9fff]+/g';
const home=await ev(`(document.body.innerText.match(${JA})||[]).length`);if(home){bad++;console.log('home leftover',home)}
for(const [id,p] of Object.entries(routes.pages)){
 const parts=(()=>{const d=JSON.parse(fs.readFileSync(`${root}/data/${id}.json`));return (d.reader_pages||d.ending_pages||[0]).length})();
 for(let k=1;k<=parts;k++){count++;
  await ev(`location.hash='#/read/${id}${k>1?'/'+k:''}'`);await wait(180);
  if(p.kind==='sheet'){await ev(`document.querySelector('#sheet-confirm').click()`);await wait(80)}
  const r=JSON.parse(await ev(`JSON.stringify({ja:(document.body.innerText.match(${JA})||[]).length,len:document.querySelector('#main').innerText.length,err:!!document.querySelector('.error-panel'),next:document.querySelectorAll('.reader-next,.cinematic-actions .button').length,wide:document.documentElement.scrollWidth>innerWidth,dead:[...document.querySelectorAll('#main a[href^="#/read/"]')].filter(a=>!routes.pages[a.getAttribute('href').split('/')[2]]).length,brace:/[{}]/.test(document.querySelector('#main').innerText)})`));
  const exp=p.kind==='sheet'&&/^第一章/.test(p.path)?1:p.path==='マーダーミステリー終了後に'?1:0;
  if(r.ja>exp||r.len<30&&!r.next||r.err||r.wide||r.dead||r.brace){bad++;console.log(id,p.kind,'part',k,JSON.stringify(r))}
 }}
// stage pages must offer a way forward
const src=path.resolve(import.meta.dirname,'source/data');let nx=0,nj=0;for(const id of Object.keys(routes.pages)){const a=fs.readFileSync(`${src}/${id}.json`,'utf8'),b=fs.readFileSync(`${root}/data/${id}.json`,'utf8');nj+=(a.match(/"label":"[^"]*(次へ進む|最終章へ進む)/g)||[]).length;nx+=(b.match(/"next":true/g)||[]).length}
console.log('next buttons ja/en',nj,nx);
const safe='f7298570948d';await ev(`location.hash='#/read/${safe}'`);await wait(400);await shot('intro',false);
await size(390,844,true);for(const id of Object.keys(routes.pages)){await ev(`location.hash='#/read/${id}'`);await wait(120);await ev(`document.querySelector('#sheet-dialog').open&&document.querySelector('#sheet-confirm').click()`);if(await ev('document.documentElement.scrollWidth>innerWidth')){bad++;console.log(id,'too wide on phone')}}await ev(`location.hash='#/'`);await wait(500);await shot('home-phone',false);
console.log(lang,'page views',count,'bad',bad,'errors',[...new Set(errs)].join(' | ')||'none');
ws.close();edge.kill();srv.close();process.exit(0);
