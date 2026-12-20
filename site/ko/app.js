'use strict';
const main=document.querySelector('#main');
const characters=[
 {name:'ハレ',en:'HARE',age:'11세 / 남',description:'병원에서 가장 나이가 많다. 검은 곱슬머리가 특징.',image:'b5919323b90d0bb4'},
 {name:'ユキ',en:'YUKI',age:'10세 / 여',description:'머리가 좋아 시험은 언제나 1등.',image:'28a6ef1525bbfeb4'},
 {name:'ホシノ',en:'HOSHINO',age:'9세 / 여',description:'가장 어리지만 예의 바르고 어른스럽다. 손재주가 좋다.',image:'141f24ffac0cf4f4'},
 {name:'タイヨウ',en:'TAIYO',age:'9세 / 남',description:'활기찬 남자아이. 손재주가 좋고 만들기가 취미.',image:'018ded538dfdd414'}
];
const relatedVideos={
 '星空のマリス':'https://www.youtube.com/watch?v=ixVY-CywqUE',
 '荒廃のマリス':'https://www.youtube.com/watch?v=CmCMKq3AIHU'
};
let routes,home,renderToken=0,timerTick=null,pendingSheet=null,lastMainRoute=null;
const openCards=new Map(),loadingCards=new Set();
let cardZ=0;
const KEY='gensou-malice-ko-v1';
const NAMES={"ハレ": "하레", "ユキ": "유키", "ホシノ": "호시노", "タイヨウ": "타이요"},CHAPTERS={"第一章": "제1장", "第二章": "제2장", "第三章": "제3장", "最終章": "최종장", "終幕": "종막"};
const nameOf=k=>NAMES[k]||k,chapterOf=k=>CHAPTERS[k]||k;
const storage={get(k,fallback=null){try{return JSON.parse(localStorage.getItem(KEY+':'+k))??fallback;}catch{return fallback;}},set(k,v){try{localStorage.setItem(KEY+':'+k,JSON.stringify(v));}catch{}}};
const e=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const copy=(...sentences)=>sentences.map(parts=>'<span class="copy-sentence">'+parts.map(part=>'<span class="copy-phrase">'+e(part)+'</span>').join('')+'</span>').join('');
const routeFor=path=>'#/read/'+routes.ids[path];
const own=()=>storage.get('character');
const sheetDialog=document.querySelector('#sheet-dialog');
const imageDialog=document.querySelector('#image-dialog');
const cardLayer=document.querySelector('#card-layer');
const menu=document.querySelector('.menu-toggle');
document.querySelector('.skip-link').addEventListener('click',ev=>{ev.preventDefault();main.focus();main.scrollIntoView();});
menu.addEventListener('click',()=>{const open=menu.getAttribute('aria-expanded')!=='true';menu.setAttribute('aria-expanded',String(open));menu.setAttribute('aria-label',open?'메뉴 닫기':'메뉴 열기');document.querySelector('#main-nav').classList.toggle('is-open',open);});
function closeMenu(){menu.setAttribute('aria-expanded','false');menu.setAttribute('aria-label','메뉴 열기');document.querySelector('#main-nav').classList.remove('is-open');}
document.querySelector('#main-nav').addEventListener('click',closeMenu);
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&menu.getAttribute('aria-expanded')==='true'){closeMenu();menu.focus();}});
sheetDialog.addEventListener('click',ev=>{if(ev.target===sheetDialog)sheetDialog.close('cancel');});
sheetDialog.addEventListener('close',()=>{if(sheetDialog.returnValue!=='confirmed'&&pendingSheet){const {fallback,fromCard}=pendingSheet;pendingSheet=null;if(!fromCard)location.replace(fallback);}});
document.querySelector('#sheet-confirm').addEventListener('click',()=>{if(!pendingSheet)return;const {page,onConfirm}=pendingSheet;storage.set('character',page.character);syncCharacterSelection();pendingSheet=null;sheetDialog.close('confirmed');if(onConfirm)onConfirm(page);else renderReader(page);});
function syncCharacterSelection(){
 if(!routes)return;
 document.querySelectorAll('a.quick-sheet').forEach(link=>{
  const previous=routes.pages[link.getAttribute('href')?.split('/')[2]];
  if(previous?.chapter&&routes.ids[previous.chapter+own()]){link.href=routeFor(previous.chapter+own());link.textContent='%s의 시트'.replaceAll('%s',nameOf(own()));}
 });
 document.querySelectorAll('a.reader-link').forEach(link=>{
  const page=routes.pages[link.getAttribute('href')?.split('/')[2]];
  link.classList.toggle('own-sheet',page?.kind==='sheet'&&page.character===own());
 });
}
window.addEventListener('storage',event=>{if(event.key===KEY+':character')syncCharacterSelection();});
imageDialog.addEventListener('click',ev=>{if(ev.target===imageDialog)imageDialog.close();});
document.addEventListener('click',ev=>{
 if(ev.defaultPrevented||ev.button!==0||ev.metaKey||ev.ctrlKey||ev.shiftKey||ev.altKey)return;
 const link=ev.target.closest('a.reader-link,a.quick-sheet,.reader-text a');
 if(!link||!link.getAttribute('href')?.startsWith('#/read/'))return;
 const id=link.getAttribute('href').split('/')[2],page=routes?.pages[id];
 if(!page||page.kind==='stage')return;
 ev.preventDefault();openCard(id);
});

async function openCard(id){
 if(loadingCards.has(id))return;
 loadingCards.add(id);
 const opener=document.activeElement;
 try{
  const response=await fetch('data/'+id+'.json');if(!response.ok)throw Error('card load');
  const page=await response.json();
  if(page.kind==='sheet'&&sheetDialog.open)return;
  const show=()=>showCard(page,opener);
  if(!sheetGuard(page,{onConfirm:show}))show();
 }catch{
  showCard({id,kind:'info',title:'카드를 불러오지 못했습니다',failed:true,blocks:[{type:'text',text:'통신 환경을 확인하고 카드를 다시 열어 주세요.',html:'<p>통신 환경을 확인하고 카드를 다시 열어 주세요.</p>'}]},opener);
 }finally{loadingCards.delete(id);}
}
function focusCard(card){card.style.zIndex=String(++cardZ);}
function positionCard(card,x,y){
 const bounds=card.getBoundingClientRect();
 const viewport=window.visualViewport;
 const originX=viewport?.offsetLeft||0,originY=viewport?.offsetTop||0;
 const width=Math.min(document.documentElement.clientWidth,viewport?.width||window.innerWidth);
 const height=Math.min(window.innerHeight,viewport?.height||window.innerHeight);
 const left=Math.max(originX+8,Math.min(x,originX+width-bounds.width-8));
 const top=Math.max(originY+8,Math.min(y,originY+height-bounds.height-8));
 card.style.left=left+'px';card.style.top=top+'px';
}
function showCard(page,opener=document.activeElement){
 let entry=openCards.get(page.id);
 if(entry&&!entry.page.failed&&!page.failed){
  entry.card.classList.remove('is-minimized');
  entry.card.querySelector('.card-minimize').setAttribute('aria-expanded','true');
  entry.card.querySelector('.card-minimize').setAttribute('aria-label','카드 접기');
  entry.card.querySelector('.card-minimize').textContent='−';
  positionCard(entry.card,parseFloat(entry.card.style.left),parseFloat(entry.card.style.top));
  focusCard(entry.card);entry.card.focus({preventScroll:true});return;
 }
 if(entry){entry.card.remove();openCards.delete(page.id);}
 const card=document.createElement('section');
 const title=page.kind==='sheet'?nameOf(page.character):page.title;
 const category=page.kind==='sheet'?(chapterOf(page.chapter)+' / 캐릭터 시트'):page.kind==='clue'?'조사 정보':'안내';
 card.className='floating-card';card.dataset.cardId=page.id;card.tabIndex=-1;
 card.setAttribute('role','region');card.setAttribute('aria-labelledby','card-title-'+page.id);
 card.innerHTML=`<header class="card-header" tabindex="0" aria-label="${'%s 카드 이동'.replaceAll('%s',e(title))}" title="제목 부분을 드래그하면 옮길 수 있습니다. 방향키로도 옮길 수 있습니다."><div><p>${e(category)}</p><h2 id="card-title-${page.id}">${e(title)}</h2></div><div class="card-window-controls"><button class="card-minimize" type="button" aria-label="카드 접기" aria-expanded="true">−</button><button class="card-close" type="button" aria-label="카드 닫기">×</button></div></header><div class="card-content">${renderBlocks(page)}</div><footer class="card-footer"><span>제목을 잡고 이동</span><a href="#/read/${e(page.id)}" target="_blank" rel="noopener">다른 탭에서 열기</a></footer>`;
 const close=()=>{const focused=card.contains(document.activeElement);openCards.delete(page.id);card.remove();if(focused){if(opener?.isConnected)opener.focus({preventScroll:true});else main.focus({preventScroll:true});}};
 card.querySelector('.card-close').addEventListener('click',close);
 card.querySelector('.card-minimize').addEventListener('click',event=>{
  const minimized=card.classList.toggle('is-minimized');
  event.currentTarget.setAttribute('aria-expanded',String(!minimized));
  event.currentTarget.setAttribute('aria-label',minimized?'카드 펼치기':'카드 접기');
  event.currentTarget.textContent=minimized?'+':'−';
  positionCard(card,parseFloat(card.style.left),parseFloat(card.style.top));focusCard(card);
 });
 card.addEventListener('pointerdown',()=>focusCard(card),{capture:true});
 card.addEventListener('keydown',event=>{if(event.key==='Escape'){event.preventDefault();close();}});
 prepareReaderContent(card);
 cardLayer.append(card);openCards.set(page.id,{card,page});
 const offset=((openCards.size-1)%6)*28;
 positionCard(card,window.innerWidth-card.getBoundingClientRect().width-24-offset,100+offset);
 makeCardDraggable(card);focusCard(card);card.focus({preventScroll:true});
}
function makeCardDraggable(card){
 const header=card.querySelector('.card-header');let drag=null;
 header.addEventListener('pointerdown',event=>{
  if(event.button!==0||event.target.closest('button,a'))return;
  const bounds=card.getBoundingClientRect();
  drag={id:event.pointerId,x:event.clientX,y:event.clientY,left:bounds.left,top:bounds.top};
  header.setPointerCapture(event.pointerId);card.classList.add('is-dragging');event.preventDefault();
 });
 header.addEventListener('pointermove',event=>{if(drag&&event.pointerId===drag.id)positionCard(card,drag.left+event.clientX-drag.x,drag.top+event.clientY-drag.y);});
 const finish=()=>{drag=null;card.classList.remove('is-dragging');};
 header.addEventListener('pointerup',finish);header.addEventListener('pointercancel',finish);header.addEventListener('lostpointercapture',finish);
 header.addEventListener('keydown',event=>{
  if(event.target!==header)return;
  const deltas={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]},delta=deltas[event.key];
  if(!delta)return;event.preventDefault();const step=event.shiftKey?30:10;
  positionCard(card,parseFloat(card.style.left)+delta[0]*step,parseFloat(card.style.top)+delta[1]*step);focusCard(card);
 });
}
const repositionCards=()=>openCards.forEach(({card})=>positionCard(card,parseFloat(card.style.left),parseFloat(card.style.top)));
window.addEventListener('resize',repositionCards);
window.visualViewport?.addEventListener('resize',repositionCards);
function prepareReaderContent(container){
 container.querySelectorAll('[data-image]').forEach(btn=>btn.addEventListener('click',()=>{const im=imageDialog.querySelector('img');im.src=btn.dataset.image;im.alt=btn.dataset.alt;imageDialog.showModal();}));
 container.querySelectorAll('.reader-text a').forEach(a=>{if(a.getAttribute('href')?.startsWith('http')){a.target='_blank';a.rel='noopener';}});
}

function homeView(){
 document.body.classList.remove('reader-mode','title-screen-mode');
 document.title='환상의 마리스 | 무료 머더 미스터리';
 const resume=storage.get('progress');
 const resumeMeta=resume&&routes.pages[resume];
 const resumePart=resumeMeta?.path==='終幕'?storage.get('ending-part',1):storage.get('reader-part:'+resume,1);
 const resumeRoute=resumeMeta?'#/read/'+resume+(resumePart>1?'/'+resumePart:''):'#/';
 main.innerHTML=`
 <section class="hero" aria-label="환상의 마리스">
  <div class="hero-art"><img src="assets/3520b5158d30afb3.webp" alt="푸른 빛이 비쳐 드는 병원 복도와 휠체어 한 대. 환상의 마리스 메인 비주얼." fetchpriority="high"></div>
  <div class="hero-copy"><p class="eyebrow">무료 머더 미스터리</p><h1>환상의 <br><span>마리스</span></h1><p class="hero-lead">———아이들의 세계는<br>그것이 전부였다.</p><div class="actions"><a class="button primary" href="#guide">게임 시작하기</a><a class="text-link" href="#story">이야기 알아보기</a></div>${resumeMeta?`<a class="resume-link" href="${e(resumeRoute)}">이어서 읽기 (${e(resumeMeta.chapter?chapterOf(resumeMeta.chapter):resumeMeta.title)})</a>`:''}</div>
  <dl class="facts"><div class="fact"><dt>플레이 인원</dt><dd>4<small>인 전용</small></dd></div><div class="fact"><dt>플레이 시간</dt><dd><small>약 </small>2<small>시간 </small>30<small>분</small></dd></div><div class="fact"><dt>게임 마스터</dt><dd>불필요</dd></div><div class="fact"><dt>플레이 요금</dt><dd>무료</dd></div></dl>
 </section>
 <section id="story" class="section story-section"><div class="story-label"><p class="eyebrow">STORY / 이야기</p><h2 class="section-heading">하얀 벽과 천장,<br>긴 복도.</h2></div><div class="story-body">${home.blocks[4].html}</div></section>
 <section id="characters" class="section characters-section"><div class="section-top"><div><p class="eyebrow">CHARACTERS / 등장인물</p><h2 class="section-heading">네 명의 아이들.</h2></div><p class="section-intro">${copy(['이 이야기를 살아갈 사람은 바로 여러분입니다. 누가 어떤 캐릭터를 맡을지 넷이서 상의해 정해 주세요.'])}</p></div><div class="character-grid">${characters.map(c=>`<article class="character-card"><div class="character-portrait"><span class="character-en" aria-hidden="true">${c.en}</span><img src="assets/${c.image}.webp" alt="${nameOf(c.name)}" loading="lazy" width="167" height="287"></div><div class="character-info"><h3 class="character-name">${nameOf(c.name)}</h3><p class="character-age">${c.age}</p><p class="character-description">${c.description}</p></div></article>`).join('')}</div><p class="character-note">${copy(['위의 4명 중에서 각자 담당할 캐릭터를 상의해 정해 주세요. 정해졌다면 다음으로 진행해 주세요.'])}</p></section>
 <section id="guide" class="section guide-section"><div class="guide-title"><p class="eyebrow">HOW TO PLAY / 플레이 방법</p><h2 class="section-heading">네 사람이 모였다면,<br>이야기 속으로.</h2><p>${copy(['처음 하시는 분이나 초보자를 위한 머더 미스터리입니다. 스마트폰만으로도 플레이할 수 있습니다.'])}</p></div><div><div class="preparation"><div class="prep-row"><h3>함께 플레이할 네 명 모으기</h3><p>${copy(['담당할 캐릭터를 상의해 정합시다. 게임 마스터는 필요 없습니다.'])}</p></div><div class="prep-row"><h3>통화를 연결하고 이 페이지 열기</h3><p>${copy(['LINE이나 Discord 같은 통화 앱을 준비해 주세요. 플레이어 전원이 브라우저에서 이 페이지를 엽니다.'])}</p></div><div class="prep-row"><h3>한 사람이 진행 맡기</h3><p>${copy(['각 페이지의 안내에 따라 진행합니다. 처음 플레이하시는 분은 ‘시작하기 전에’도 읽어 주세요.'])}</p></div></div><a class="button primary" href="${routeFor('導入')}">준비됐으니 시작하기</a><div class="guide-links"><a href="${routeFor('マーダーミステリーを始める前に')}" target="_blank" rel="noopener">머더 미스터리를 시작하기 전에</a><a href="https://ibarayugi.booth.pm/items/6193627" target="_blank" rel="noopener">코코포리아판 (BOOTH, 일본어)</a></div><details class="source-guide"><summary>플레이 안내 전체 읽기</summary>${home.blocks[2].html}</details></div></section>`;
 lastMainRoute=null;
 const anchor=location.hash.slice(1);
 if(['story','characters','guide'].includes(anchor)){requestAnimationFrame(()=>document.getElementById(anchor)?.scrollIntoView());}
}

function sheetGuard(page,{onConfirm}={}){
 if(page.kind!=='sheet')return false;
 if(!onConfirm){document.body.classList.add('reader-mode');main.innerHTML='<div class="loading">캐릭터를 확인해 주세요.</div>';}
 const c=characters.find(x=>x.name===page.character);
 document.querySelector('#sheet-dialog-body').innerHTML=`<div class="sheet-confirm-name"><img src="assets/${c.image}.webp" alt="${e(nameOf(c.name))}"><div><span class="sidebar-label">${e(chapterOf(page.chapter))}</span><br><strong>${e(nameOf(c.name))}</strong></div></div>`;
 document.querySelector('#sheet-dialog-instruction').innerHTML=copy(['%s의 캐릭터 시트를 엽니다. 자신이 담당하는 캐릭터가 맞는지 확인해 주세요.'.replaceAll('%s',nameOf(page.character))]);
 document.querySelector('#sheet-confirm').textContent='%s의 시트 열기'.replaceAll('%s',nameOf(page.character));
 pendingSheet={page,fallback:lastMainRoute||routeFor(page.chapter==='第一章'?'導入':page.chapter),onConfirm,fromCard:!!onConfirm};
 sheetDialog.returnValue='';sheetDialog.showModal();
 return true;
}

function isNext(b){return b.type==='link'&&!!b.next;}
function renderLink(b){
 if(b.image){
  const related=b.href.startsWith('#/read/')?routes.pages[b.href.split('/')[2]]:null;
  const videoUrl=relatedVideos[related?.path];
  const label=videoUrl?'%s의 PV를 YouTube 새 탭에서 열기'.replaceAll('%s',related.title):null;
  return `<a class="linked-image" href="${e(videoUrl||b.href)}" ${videoUrl||b.newTab?'target="_blank" rel="noopener"':''}${label?' aria-label="'+e(label)+'"':''}><img src="${e(b.image)}" alt="${e(videoUrl?related.title:b.alt||b.label)}" loading="lazy"></a>`;
 }
 const text=b.label.replace(/→/g,'').trim();
 if(isNext(b))return `<div class="reader-next"><a class="button primary" href="${e(b.href)}">${e(text)}</a></div>`;
 let pageMeta=null;
 if(b.href.startsWith('#/read/'))pageMeta=routes.pages[b.href.split('/').at(-1)];
 return `<a class="reader-link${pageMeta?.character===own()?' own-sheet':''}" href="${e(b.href)}" ${b.newTab?'target="_blank" rel="noopener"':''}>${e(text)}</a>`;
}
function renderBlocks(page){
 let out='',links=[];
 const flush=()=>{if(links.length){out+='<div class="reader-links">'+links.join('')+'</div>';links=[];}};
 page.blocks.forEach((b,i)=>{
  if(b.type==='link'&&!b.image&&!isNext(b)){
   if(page.path==='nazoheya'&&b.floor){flush();out+='<div class="floor-depth-space" aria-hidden="true"></div>';}
   links.push(renderLink(b));return;
  }
  flush();
  if(b.type==='text'){
   if(i===0&&b.text===page.title)return;
   if(page.path==='最終章'&&b.evidence){
    out+='<div class="reader-links evidence-links">'+['第一章','第二章','第三章'].map(chapter=>renderLink({type:'link',label:'%s: 증거품 목록'.replaceAll('%s',chapterOf(chapter)),href:routeFor(chapter+'の証拠品一覧'),newTab:true})).join('')+'</div>';
    return;
   }
   let html=b.html;
   if(page.path==='終幕')html=html.replace(/<(p|h[1-6])>(?:\s*<br\s*\/?>\s*)+/gi,'<$1>');
   out+='<div class="reader-block reader-text'+(page.kind==='clue'?' clue-text':'')+(page.path==='終幕'?' ending-text':'')+'">'+html+'</div>';
  }else if(b.type==='link')out+=renderLink(b);
  else if(b.type==='image'){
   if(page.kind==='sheet')out+=`<img class="reader-portrait" src="${e(b.src)}" alt="${e(b.alt)}">`;
   else out+=`<button class="reader-image-button" data-image="${e(b.src)}" data-alt="${e(b.alt)}" aria-label="${'%s 확대'.replaceAll('%s',e(b.alt))}"><img src="${e(b.src)}" alt="${e(b.alt)}" loading="lazy"></button><p class="image-caption">탭하여 확대</p>`;
  }else if(b.type==='embed'&&b.src){out+=`<a class="text-link" href="${e(b.src)}" target="_blank" rel="noopener">미디어 열기</a>`;}
 });
 flush();return out;
}
function chapterHeading(page){
 const chapter=page.kind==='stage'&&page.heading;
 if(!chapter)return '<h1 class="reader-title">'+e(page.title)+'</h1>';
 return `<div class="chapter-title"><p class="chapter-label">${e(chapter[1])}</p><h1 class="reader-title" aria-label="${e(page.title)}">${e(chapter[2])}</h1></div>`;
}
function renderReader(page,part=1){
 clearInterval(timerTick);timerTick=null;
 let pagination='';
 const sections=page.reader_pages||page.ending_pages;
 if(sections){
  const total=sections.length;
  part=Math.max(1,Math.min(total,Number.isFinite(part)?Math.floor(part):1));
  page={...page,...sections[part-1]};
  storage.set('reader-part:'+page.id,part);
  if(page.path==='終幕')storage.set('ending-part',part);
  const lastLink=page.path==='終幕'?'<a class="button primary" href="#/">소개 페이지로 돌아가기</a>':'';
  pagination=`<nav class="ending-pagination" aria-label="페이지 이동"><div>${part>1?`<a class="button" href="#/read/${e(page.id)}/${part-1}">이전 페이지로</a>`:''}</div><span>${part} / ${total}</span><div>${part<total?`<a class="button primary" href="#/read/${e(page.id)}/${part+1}">다음으로</a>`:lastLink}</div></nav>`;
 }
 document.body.classList.add('reader-mode');
 document.body.classList.toggle('title-screen-mode',!!page.cinematic);
 document.title=page.title+' | 환상의 마리스';
 document.documentElement.style.setProperty('--body-size',(storage.get('font',17)/16)+'rem');
 const stage=page.kind==='stage';
 if(stage){storage.set('progress',page.id);lastMainRoute='#/read/'+page.id+(sections?'/'+part:'');}
 if(page.cinematic){
  const next=page.blocks.find(isNext);
  main.innerHTML=`<section class="cinematic-screen" aria-label="종막 타이틀"><h1 class="cinematic-title"><small>종막</small><span>환상의 마리스</span></h1><div class="cinematic-actions"><a class="text-link" href="#/read/${e(page.id)}/${part-1}">이전 페이지로</a>${next?renderLink(next):''}</div></section>`;
  window.scrollTo(0,0);main.focus({preventScroll:true});return;
 }
 const category={sheet:'캐릭터 시트',stage:'이야기 진행',clue:'조사 정보',info:'안내'}[page.kind];
 const sheetChapter=page.chapter==='最終章'?'第三章':page.chapter;
 const quick=(own()&&sheetChapter&&routes.ids[sheetChapter+own()]&&page.kind!=='sheet')?`<p class="sidebar-label">당신의 캐릭터</p><a class="quick-sheet" target="_blank" rel="noopener" href="${routeFor(sheetChapter+own())}">${'%s의 시트'.replaceAll('%s',e(nameOf(own())))}</a>`:'';
 main.innerHTML=`<div class="reader-shell"><aside class="reader-sidebar" aria-label="읽기 도구"><p class="eyebrow">MALICE OF ILLUSION</p><div class="current-chapter">${e(page.chapter?chapterOf(page.chapter):'환상의 마리스')}</div><div class="reader-controls"><span>글자</span><button type="button" data-font="-1" aria-label="글자 작게">A<span class="font-sign" aria-hidden="true">−</span></button><button type="button" data-font="1" aria-label="글자 크게">A<span class="font-sign" aria-hidden="true">+</span></button></div>${quick}${stage&&page.minutes?`<div class="timer-panel"><p class="timer-label">이 기기의 타이머</p><output class="timer-clock" aria-label="남은 시간">${String(page.minutes).padStart(2,'0')}:00</output><div class="timer-buttons"><button type="button" id="timer-toggle">시작</button><button type="button" id="timer-reset">초기화</button></div><p class="timer-note">모두 함께 시간을 맞춰 시작해 주세요.</p></div>`:''}<a class="sidebar-return" href="#/">소개 페이지로</a></aside><article class="reader-content"><p class="reader-category">${e(category)}</p>${chapterHeading(page)}${renderBlocks(page)}${pagination}${page.kind!=='stage'?'<div class="reader-close">다 읽었다면 이 탭을 닫고 진행 중인 페이지로 돌아가 주세요.</div>':''}</article></div>`;
 if(stage&&page.minutes)setupTimer(page);
 main.querySelectorAll('[data-font]').forEach(btn=>btn.addEventListener('click',()=>{const size=Math.max(16,Math.min(24,storage.get('font',17)+Number(btn.dataset.font)));storage.set('font',size);document.documentElement.style.setProperty('--body-size',(size/16)+'rem');}));
 prepareReaderContent(main);
 window.scrollTo(0,0);
 main.focus({preventScroll:true});
}
function setupTimer(page){
 const key='timer:'+page.id,full=page.minutes*60;
 let state=storage.get(key,{remaining:full,until:null});
 const clock=main.querySelector('.timer-clock'),toggle=main.querySelector('#timer-toggle'),reset=main.querySelector('#timer-reset');
 function remaining(){return state.until?Math.max(0,Math.ceil((state.until-Date.now())/1000)):state.remaining;}
 function draw(){const seconds=remaining();clock.textContent=Math.floor(seconds/60).toString().padStart(2,'0')+':'+(seconds%60).toString().padStart(2,'0');toggle.textContent=state.until?'일시정지':'시작';if(seconds===0){if(state.until){state={remaining:0,until:null};storage.set(key,state);}toggle.textContent='종료';toggle.disabled=true;clock.setAttribute('aria-label','시간이 다 되었습니다');}}
 toggle.addEventListener('click',()=>{if(state.until)state={remaining:remaining(),until:null};else state={remaining:state.remaining,until:Date.now()+state.remaining*1000};storage.set(key,state);draw();});
 reset.addEventListener('click',()=>{state={remaining:full,until:null};storage.set(key,state);toggle.disabled=false;clock.removeAttribute('aria-label');draw();});
 draw();timerTick=setInterval(draw,500);
}
async function navigate(){
 const token=++renderToken;
 clearInterval(timerTick);timerTick=null;
 const hash=location.hash;
 if(sheetDialog.open){pendingSheet=null;sheetDialog.close();}
 if(!hash.startsWith('#/read/')){homeView();if(!['#story','#characters','#guide'].includes(hash))window.scrollTo(0,0);return;}
 const id=hash.split('/')[2];
 if(!routes.pages[id]){showError('페이지를 찾을 수 없습니다.');return;}
 try{
  const res=await fetch('data/'+id+'.json');if(!res.ok)throw Error('missing page');
  const page=await res.json();if(token!==renderToken)return;
  if(page.path==='幻想のマリス'){location.replace('#/');return;}
  if(!sheetGuard(page))renderReader(page,Number(hash.split('/')[3]||1));
 }catch{showError('페이지를 불러오지 못했습니다. 통신 환경을 확인하고 다시 열어 주세요.');}
}
function showError(message){main.innerHTML='<div class="error-panel"><h1>'+e(message)+'</h1><a class="button" href="#/">소개 페이지로 돌아가기</a></div>';}
async function init(){
 try{
  const [r,h]=await Promise.all([fetch('routes.json'),fetch('home.json')]);
  if(!r.ok||!h.ok)throw Error('data load');
  [routes,home]=await Promise.all([r.json(),h.json()]);
  window.addEventListener('hashchange',navigate);await navigate();
 }catch{showError('페이지를 준비하지 못했습니다. 잠시 후 새로고침해 주세요.');}
}
init();
