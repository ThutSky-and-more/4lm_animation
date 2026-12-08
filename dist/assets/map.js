const COLORS = ['#ffb05d', '#b6a3ee', '#59d5df'];
const MODES = ['Bahn', 'Bus', 'Fähre / Schiff'];
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const mix = (a, b, t) => a + (b - a) * t;
const VIEWS = {
  all: {lon: 9.37, lat: 47.57, span: 2.6},
  west: {lon: 8.91, lat: 47.68, span: 1.25},
  north: {lon: 9.61, lat: 47.91, span: 1.5},
  lake: {lon: 9.34, lat: 47.63, span: 1.15},
  east: {lon: 9.86, lat: 47.37, span: 1.2},
  south: {lon: 9.43, lat: 47.20, span: 1.35}
};
const STORY = [
  {time: 4.5 * 3600, view: 'all'}, {time: 7.5 * 3600, view: 'all'},
  {time: 9 * 3600, view: 'west'}, {time: 11 * 3600, view: 'north'},
  {time: 13 * 3600, view: 'lake'}, {time: 16 * 3600, view: 'east'},
  {time: 18 * 3600, view: 'south'}, {time: 23 * 3600, view: 'all'}
];
const CITIES = [
  ['Konstanz / Kreuzlingen',9.177,47.654,1],['St.Gallen',9.369,47.424,1],
  ['Friedrichshafen',9.48,47.652,1],['Bregenz',9.74,47.501,1],
  ['Schaffhausen',8.635,47.696,1],['Vaduz',9.522,47.141,1],
  ['Ravensburg',9.61,47.785,1],['Lindau',9.683,47.548,1],
  ['Weinfelden',9.106,47.566,2],['Frauenfeld',8.898,47.56,2],
  ['Romanshorn',9.379,47.564,2],['Singen',8.84,47.76,2],
  ['Dornbirn',9.744,47.416,2],['Feldkirch',9.599,47.241,2],
  ['Bludenz',9.815,47.155,2],['Appenzell',9.408,47.329,2],
  ['Aulendorf',9.638,47.955,2],['Wangen',9.83,47.689,2],
  ['Leutkirch',10.022,47.826,2],['Überlingen',9.162,47.769,2],
  ['Buchs',9.479,47.168,2],['Winterthur',8.724,47.5,2],
  ['Radolfzell',8.969,47.738,3],['Stockach',9.011,47.848,3],
  ['Herisau',9.278,47.385,3],['Wil',9.048,47.462,3],
  ['Rorschach',9.504,47.478,3],['Arbon',9.434,47.514,3],
  ['Schaan',9.51,47.168,3],['Meersburg',9.27,47.693,3],
  ['Bad Waldsee',9.751,47.922,3],['Oberstaufen',10.024,47.554,3],
  ['Isny',10.04,47.69,3],['Sargans',9.443,47.046,3],
  ['Wattwil',9.087,47.299,3],['Nesslau',9.201,47.227,3]
];
let network, geography, buckets, edges;
let activeModes = [true, true, true];
let playerTime = 7.5 * 3600, playing = false, speed = 300;
let lastTick = 0, dirtyStory = true, scrollState = {time: STORY[0].time, camera: {...VIEWS.all}, progress: 0};
const maps = [];
const clock = time => {
  const minutes = Math.floor(clamp(time, 0, 86399) / 60);
  return `${String(Math.floor(minutes / 60)).padStart(2,'0')}:${String(minutes % 60).padStart(2,'0')}`;
};

async function readTimetable() {
  // The compressed snapshot keeps the first download small and works on static hosts.
  if ('DecompressionStream' in window) {
    const res = await fetch(new URL('timetable.json.gz', import.meta.url));
    if (res.ok) {
      try {
        const bytes = await res.arrayBuffer();
        const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
        return await new Response(stream).json();
      } catch (e) { console.warn('Compressed timetable unavailable; loading JSON.', e); }
    }
  }
  const res = await fetch(new URL('timetable.json', import.meta.url));
  if (!res.ok) throw new Error('Die Fahrplandaten konnten nicht geladen werden.');
  return res.json();
}

function prepareNetwork() {
  if (!Array.isArray(network.trips) || !network.trips.length || !network.stops?.length) throw new Error('Der Fahrplan enthält keine Fahrten.');
  buckets = Array.from({length: 360}, () => []);
  const segments = new Map();
  for (const trip of network.trips) {
    const ev = trip[2];
    trip.start = ev[0][2]; trip.end = ev[ev.length - 1][1];
    trip.mode = network.routes[trip[0]][1];
    for (let b = Math.max(0, Math.floor(trip.start / 300)); b <= Math.min(buckets.length - 1, Math.floor(trip.end / 300)); b++) buckets[b].push(trip);
    for (let i = 1; i < ev.length; i++) {
      const a = network.stops[ev[i-1][0]], b = network.stops[ev[i][0]];
      const ka = `${a[1]},${a[2]}`, kb = `${b[1]},${b[2]}`;
      if (ka === kb) continue;
      const key = `${trip.mode}|${ka < kb ? ka+'|'+kb : kb+'|'+ka}`;
      if (!segments.has(key)) segments.set(key, {a, b, mode: trip.mode});
    }
  }
  edges = [...segments.values()];
}

function positionAt(trip, time) {
  if (time < trip.start || time >= trip.end) return null;
  const ev = trip[2];
  let lo = 0, hi = ev.length - 1;
  while (lo < hi) { const mid = Math.ceil((lo + hi) / 2); if (ev[mid][1] <= time) lo = mid; else hi = mid - 1; }
  const a = ev[lo], b = ev[Math.min(lo + 1, ev.length - 1)];
  const sa = network.stops[a[0]], sb = network.stops[b[0]];
  if (time < a[2] || a === b) return {lon:sa[1],lat:sa[2],from:sa[0],to:sb[0],arrival:b[1]};
  const f = clamp((time - a[2]) / Math.max(1, b[1] - a[2]),0,1);
  return {lon:mix(sa[1],sb[1],f),lat:mix(sa[2],sb[2],f),from:sa[0],to:sb[0],arrival:b[1]};
}

class TransitMap {
  constructor(canvas) {
    this.canvas = canvas; this.ctx = canvas.getContext('2d', {alpha:false});
    this.type = canvas.dataset.map; this.camera = {...VIEWS.all}; this.target = {...VIEWS.all};
    this.base = document.createElement('canvas'); this.baseCtx = this.base.getContext('2d', {alpha:false});
    this.visible = false; this.backgroundKey = ''; this.points = []; this.count = 0;
    this.resizeObserver = new ResizeObserver(() => { this.resize(); }); this.resizeObserver.observe(canvas);
    this.resize();
    const observer = new IntersectionObserver(entries => {this.visible = entries[0].isIntersecting;}, {rootMargin:'100px'}); observer.observe(canvas);
  }
  resize() {
    const rect = this.canvas.getBoundingClientRect();
    this.w = Math.max(1, rect.width); this.h = Math.max(1, rect.height); this.dpr = Math.min(2, devicePixelRatio || 1);
    for (const c of [this.canvas, this.base]) {c.width = Math.round(this.w*this.dpr);c.height=Math.round(this.h*this.dpr);}
    this.backgroundKey='';this.renderKey='';
  }
  projection() {
    const mobile = this.w < 620;
    let v = {x: 18, y: 22, w: this.w-36, h: this.h-40};
    if (this.type === 'story') v = mobile ? {x:10,y:55,w:this.w-20,h:this.h*.56} : {x:this.w*.30,y:40,w:this.w*.68-25,h:this.h-85};
    const scale = Math.min(v.w/(this.camera.span*.676), v.h/(this.camera.span*.57));
    this.scale = scale; this.cx=v.x+v.w/2; this.cy=v.y+v.h/2;
  }
  project(lon,lat) {return [this.cx+(lon-this.camera.lon)*.676*this.scale,this.cy-(lat-this.camera.lat)*this.scale];}
  path(ctx,ring,close=true) {
    ctx.beginPath();
    ring.forEach(([x,y],i) => {const p=this.project(x,y);if(i)ctx.lineTo(...p);else ctx.moveTo(...p);});
    if(close)ctx.closePath();
  }
  drawBase() {
    const key = [this.w,this.h,...Object.values(this.camera).map(v=>v.toFixed(4)),...activeModes].join('|');
    if (key === this.backgroundKey) return;
    this.backgroundKey=key;
    const c=this.baseCtx; c.setTransform(this.dpr,0,0,this.dpr,0,0);
    c.fillStyle='#16232f'; c.fillRect(0,0,this.w,this.h);
    const palette={Switzerland:'#243441',Germany:'#223039',Austria:'#29333f',Liechtenstein:'#354650'};
    for(const country of geography.countries) for(const ring of country.rings){this.path(c,ring);c.fillStyle=palette[country.name]||'#283440';c.fill();c.strokeStyle='#75839445';c.lineWidth=1;c.stroke();}
    // A quiet geographic grid gives orientation without external map tiles.
    c.lineWidth=.5;c.strokeStyle='#b8c9d50b';
    for(let lon=8;lon<11;lon+=.2){const a=this.project(lon,46.6),b=this.project(lon,48.5);c.beginPath();c.moveTo(...a);c.lineTo(...b);c.stroke();}
    for(let lat=46.6;lat<48.5;lat+=.2){const a=this.project(8,lat),b=this.project(11,lat);c.beginPath();c.moveTo(...a);c.lineTo(...b);c.stroke();}
    for(const lake of geography.lakes)for(const ring of lake.rings){this.path(c,ring);c.fillStyle='#122c40';c.fill();c.lineWidth=1;c.strokeStyle='#3f6c864d';c.stroke();}
    // Draw each shared stop-to-stop segment once, rather than once per trip.
    for(let mode=1;mode>=0;mode--) {
      if(!activeModes[mode])continue;
      c.strokeStyle=mode===0?'#eec08c58':'#a494d52a';c.lineWidth=mode===0?1.15:.65;
      c.beginPath();
      for(const edge of edges){if(edge.mode!==mode)continue;const a=this.project(edge.a[1],edge.a[2]),b=this.project(edge.b[1],edge.b[2]);if(Math.max(a[0],b[0])<0||Math.min(a[0],b[0])>this.w||Math.max(a[1],b[1])<0||Math.min(a[1],b[1])>this.h)continue;c.moveTo(...a);c.lineTo(...b);}
      c.stroke();
    }
    if(activeModes[2]){c.strokeStyle='#63c6ce88';c.lineWidth=1.15;c.setLineDash([4,5]);c.beginPath();for(const edge of edges){if(edge.mode!==2)continue;const a=this.project(edge.a[1],edge.a[2]),b=this.project(edge.b[1],edge.b[2]);c.moveTo(...a);c.lineTo(...b);}c.stroke();c.setLineDash([]);}
    const [lx,ly]=this.project(9.34,47.635);
    c.save();c.translate(lx,ly);c.rotate(.32);c.fillStyle='#7aabc36b';c.font=`italic ${this.type==='preview'?14:18}px Georgia,serif`;c.textAlign='center';c.fillText('Bodensee',0,0);c.restore();
    const boxes=[];
    for(const [name,lon,lat,priority] of CITIES) {
      if(this.type==='preview'&&priority>1)continue;
      if(this.camera.span>1.9&&priority>2)continue;
      const [x,y]=this.project(lon,lat);
      if(x<10||x>this.w-25||y<20||y>this.h-25)continue;
      const fontSize=this.type==='preview'?10:(priority===1?12:10);
      c.font=`${priority===1?'600':'400'} ${fontSize}px Arial,sans-serif`;
      const width=c.measureText(name).width;const box=[x+6,y-10,x+width+12,y+5];
      if(boxes.some(b=>box[0]<b[2]+6&&box[2]>b[0]-6&&box[1]<b[3]+8&&box[3]>b[1]-8))continue;
      if(box[2]>this.w-12) {box[0]=x-width-12;box[2]=x-6;}
      boxes.push(box);c.fillStyle='#d0d9e9';c.beginPath();c.arc(x,y,priority===1?2:1.5,0,Math.PI*2);c.fill();
      c.strokeStyle='#1d2a37';c.lineWidth=3;c.strokeText(name,box[0],y-2);c.fillStyle=priority===1?'#dce3ee':'#abb8ca';c.fillText(name,box[0],y-2);
    }
    if(this.camera.span>1.6&&this.type!=='preview'){
      c.font='600 10px Arial,sans-serif';c.fillStyle='#b5c0ce50';c.textAlign='center';
      for(const [name,lon,lat] of [['DEUTSCHLAND',9.42,48.09],['SCHWEIZ',8.82,47.28],['ÖSTERREICH',10.08,47.29],['LIECHTENSTEIN',9.57,47.064]]){const [x,y]=this.project(lon,lat);c.fillText(name,x,y);}
      c.textAlign='left';
    }
  }
  draw(time,target=this.target) {
    const smooth=reducedMotion.matches?1:.11;
    for(const k of ['lon','lat','span'])this.camera[k]=mix(this.camera[k],target[k],smooth);
    const renderKey=[time.toFixed(2),...Object.values(this.camera).map(v=>v.toFixed(5)),...activeModes,this.w,this.h].join('|');
    if(renderKey===this.renderKey)return;this.renderKey=renderKey;
    this.projection();this.drawBase();
    const c=this.ctx;c.setTransform(1,0,0,1,0,0);c.drawImage(this.base,0,0);c.setTransform(this.dpr,0,0,this.dpr,0,0);
    const candidates=buckets[clamp(Math.floor(time/300),0,buckets.length-1)];
    const points=[];let count=0;
    for(const trip of candidates) {
      if(!activeModes[trip.mode])continue;
      const pos=positionAt(trip,time);if(!pos)continue;
      const [x,y]=this.project(pos.lon,pos.lat);
      if(x<0||x>this.w||y<0||y>this.h)continue;
      count++;points.push({x,y,trip,pos});
    }
    // Soft halo and a bright core remain readable over dense regional networks.
    for(let mode=1;mode>=0;mode--){const r=mode===0?2.2:1.6;c.fillStyle=COLORS[mode]+'24';c.beginPath();for(const p of points){if(p.trip.mode!==mode)continue;c.moveTo(p.x+r*2.8,p.y);c.arc(p.x,p.y,r*2.8,0,Math.PI*2);}c.fill();c.fillStyle=COLORS[mode];c.beginPath();for(const p of points){if(p.trip.mode!==mode)continue;c.moveTo(p.x+r,p.y);c.arc(p.x,p.y,r,0,Math.PI*2);}c.fill();}
    for(const p of points){if(p.trip.mode!==2)continue;c.fillStyle=COLORS[2]+'30';c.beginPath();c.arc(p.x,p.y,8,0,Math.PI*2);c.fill();c.save();c.translate(p.x,p.y);c.rotate(Math.PI/4);c.fillStyle=COLORS[2];c.fillRect(-2.7,-2.7,5.4,5.4);c.restore();}
    if(time>20*3600||time<5*3600){c.fillStyle='#080e1b24';c.fillRect(0,0,this.w,this.h);}
    this.points=points;this.count=count;
  }
}

function updateStory() {
  dirtyStory=false;
  const cards=[...document.querySelectorAll('.story-step')];if(!cards.length)return;
  const header=document.querySelector('.site-header').getBoundingClientRect().height;
  const targetY=header+(innerHeight-header)*.52;
  const centers=cards.map(el=>{const r=el.getBoundingClientRect();return r.top+r.height/2;});
  let i=0;while(i<centers.length-1&&centers[i+1]<targetY)i++;
  const t=i===centers.length-1?0:clamp((targetY-centers[i])/(centers[i+1]-centers[i]),0,1);
  const cur=STORY[i],next=STORY[Math.min(i+1,STORY.length-1)];
  const camT=t*t*(3-2*t),a=VIEWS[cur.view],b=VIEWS[next.view];
  scrollState={time:mix(cur.time,next.time,t),camera:{lon:mix(a.lon,b.lon,camT),lat:mix(a.lat,b.lat,camT),span:mix(a.span,b.span,camT)},progress:(i+t)/(STORY.length-1)};
  cards.forEach((el,j)=>el.classList.toggle('is-active',j===i+(t>.5?1:0)));
  const bar=document.querySelector('.story-progress span');if(bar)bar.style.transform=`scaleX(${scrollState.progress})`;
}

function wireExplorer(map) {
  const slider=document.querySelector('#time-slider');
  slider.addEventListener('input',()=>{playerTime=+slider.value;showTooltip(null);});
  const play=document.querySelector('#play-toggle');
  play.addEventListener('click',()=>{showTooltip(null);playing=!playing;play.setAttribute('aria-pressed',String(playing));play.setAttribute('aria-label',playing?'Wiedergabe pausieren':'Wiedergabe starten');play.innerHTML=playing?'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h4v14H7zm7 0h4v14h-4z"/></svg>':'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l12-7z"/></svg>';});
  document.querySelector('#speed').addEventListener('change',event=>speed=+event.target.value);
  document.querySelectorAll('[data-mode]').forEach(el=>el.addEventListener('change',()=>{activeModes[+el.dataset.mode]=el.checked;showTooltip(null);}));
  document.querySelectorAll('[data-view]').forEach(btn=>btn.addEventListener('click',()=>{map.target={...VIEWS[btn.dataset.view]};document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));showTooltip(null);}));
  document.querySelector('#zoom-in').addEventListener('click',()=>{map.target.span=clamp(map.target.span*.75,.25,4);});
  document.querySelector('#zoom-out').addEventListener('click',()=>{map.target.span=clamp(map.target.span/ .75,.25,4);});
  document.querySelector('#map-reset').addEventListener('click',()=>{map.target={...VIEWS.all};document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view==='all')));showTooltip(null);});
  let drag=null,moved=false;
  map.canvas.addEventListener('pointerdown',e=>{if(e.button!==0)return;drag={x:e.clientX,y:e.clientY,lon:map.target.lon,lat:map.target.lat,type:e.pointerType};moved=false;if(e.pointerType==='mouse')map.canvas.setPointerCapture(e.pointerId);});
  map.canvas.addEventListener('pointermove',e=>{
    if(!drag)return;
    const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
    if(!moved&&Math.hypot(dx,dy)<6)return;
    if(!moved&&drag.type==='touch'&&Math.abs(dy)>Math.abs(dx)){drag=null;return;}
    moved=true;map.canvas.classList.add('dragging');
    map.target.lon=clamp(drag.lon-dx/map.scale/.676,8,10.9);map.target.lat=clamp(drag.lat+dy/map.scale,46.6,48.5);showTooltip(null);
  });
  const endDrag=()=>{drag=null;map.canvas.classList.remove('dragging');};
  map.canvas.addEventListener('pointerup',endDrag);map.canvas.addEventListener('pointercancel',endDrag);map.canvas.addEventListener('lostpointercapture',endDrag);
  map.canvas.addEventListener('click',e=>{
    if(moved){moved=false;return;}
    const rect=map.canvas.getBoundingClientRect(),x=e.clientX-rect.left,y=e.clientY-rect.top;
    let closest=null,dist=22;
    for(const p of map.points){const d=Math.hypot(p.x-x,p.y-y);if(d<dist){closest=p;dist=d;}}
    showTooltip(closest,map);
  });
}
function showTooltip(point,map) {
  const tip=document.querySelector('#vehicle-tooltip');if(!tip)return;
  if(!point){tip.hidden=true;return;}
  const route=network.routes[point.trip[0]];
  tip.replaceChildren();
  const title=document.createElement('strong');title.textContent=`${route[0]} · ${MODES[point.trip.mode]}`;
  const line=document.createElement('span');line.textContent=`${point.pos.from} – ${point.pos.to}`;
  const dest=document.createElement('span');dest.textContent=`Richtung ${point.trip[1]||point.pos.to}`;
  const time=document.createElement('span');time.textContent=`Nächste Ankunft ${clock(point.pos.arrival)} · ${route[2]}`;
  tip.append(title,line,dest,time);tip.style.left=`${clamp(point.x+14,12,map.w-270)}px`;tip.style.top=`${clamp(point.y-80,15,map.h-150)}px`;tip.hidden=false;
}

function frame(ts) {
  requestAnimationFrame(frame);
  if(document.hidden){lastTick=ts;return;}
  if(ts-lastTick<33)return;
  const dt=lastTick?Math.min(.25,(ts-lastTick)/1000):0;lastTick=ts;
  if(dirtyStory)updateStory();
  if(playing){playerTime=(playerTime+dt*speed)%86400;const slider=document.querySelector('#time-slider');if(slider)slider.value=String(Math.floor(playerTime));}
  for(const map of maps) {
    if(!map.visible)continue;
    if(map.type==='story'){
      map.draw(scrollState.time,scrollState.camera);
      document.querySelector('#story-clock').value=clock(scrollState.time);
      document.querySelector('#story-count').textContent=map.count.toLocaleString('de-CH');
    } else if(map.type==='explore') {
      map.draw(playerTime);
      document.querySelector('#explorer-clock').value=clock(playerTime);
      document.querySelector('#explorer-count').textContent=map.count.toLocaleString('de-CH');
    } else {
      const time=reducedMotion.matches?27000:27000+(ts/1000*75)%1800;
      map.draw(time);
    }
  }
}

async function init() {
  try {
    const [geo,data]=await Promise.all([fetch(new URL('geography.json',import.meta.url)).then(r=>{if(!r.ok)throw new Error('Karte nicht verfügbar.');return r.json();}),readTimetable()]);
    geography=geo;network=data;
    if(data.format==='4lm-patterns-v1')network.trips=data.trips.map(([pi,base,number])=>{const [route,headsign,events]=data.patterns[pi];return [route,headsign,events.map(([sid,a,d])=>[sid,a+base,d+base]),number];});
    prepareNetwork();
    document.querySelectorAll('[data-map]').forEach(canvas=>{const map=new TransitMap(canvas);maps.push(map);if(map.type==='explore')wireExplorer(map);});
    document.querySelector('#story-loading')?.remove();
    const storyDate=document.querySelector('#story-date');if(storyDate)storyDate.textContent=new Date(network.date+'T12:00:00').toLocaleDateString('de-CH');
    const date=document.querySelector('#service-date');if(date)date.textContent='Fahrplantag '+new Date(network.date+'T12:00:00').toLocaleDateString('de-CH',{day:'2-digit',month:'2-digit',year:'numeric'});
    const coverage=document.querySelector('#coverage-text');
    if(coverage){const swiss=network.sources.some(s=>/swiss|schweiz|geops/i.test(s.name));coverage.textContent=`Enthaltene Quellen: ${network.sources.map(s=>s.name).join(', ')}. ${network.trips.length.toLocaleString('de-CH')} Fahrtenabschnitte im gewählten Gebiet. ${swiss?'Schweiz und Liechtenstein sowie enthaltene Grenzverbindungen sind erfasst.':'Die Schweizer Daten konnten in diesem Datenstand noch nicht ergänzt werden.'} Deutsche und österreichische Binnenverkehre können je nach Feed fehlen; die Karte ist keine vollständige Fahrplanauskunft.`;}
    window.addEventListener('scroll',()=>{dirtyStory=true;},{passive:true});window.addEventListener('resize',()=>{dirtyStory=true;},{passive:true});
    updateStory();requestAnimationFrame(frame);
  } catch(error) {
    console.error(error);
    const message='Die Karte konnte nicht geladen werden. Bitte die Seite neu laden. '+error.message;
    const loading=document.querySelector('#story-loading');if(loading)loading.textContent=message;
    const panel=document.querySelector('#map-error');if(panel){panel.hidden=false;panel.textContent=message;}
    document.querySelectorAll('#play-toggle,#time-slider').forEach(el=>el.disabled=true);
  }
}
init();
