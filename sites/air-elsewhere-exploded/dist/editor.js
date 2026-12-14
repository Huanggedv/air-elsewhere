'use strict';

const parts = window.AIR_PARTS;
const partById = new Map(parts.map(part => [part.id, part]));
const DW = 1160;
const DH = 900;
const BW = 580;
const BH = 450;
const BUFFER_SCALE = BW / DW;
const STORAGE = 'air-elsewhere-drawing-v1';
const defaults = {
  background:'#080809', line:'#f2f2f4', text:'#f4f4f6', width:1.2, style:'solid',
  explode:1, yaw:33, pitch:29, zoom:1, labels:true, language:'en',
  accents:true, leaderStyle:'solid', leaderWidth:.9, guides:true, cutaway:true,
};
const partDefaults = {visible:true,label:true,color:'',style:'',width:1,explode:1,x:0,y:0,z:0};
const ranges = {
  explode:[0,1.8],yaw:[-180,180],pitch:[-30,89],zoom:[.55,1.65],width:[.35,3],leaderWidth:[.35,2.5],
};
const partRanges = {width:[.3,3],explode:[0,2],x:[-75,75],y:[-75,75],z:[-75,75]};
const hues = {blue:'#6384ff',orange:'#ff7a4c'};
const viewAngles = {axon:[33,29],front:[0,0],side:[90,0],top:[0,89]};
const depth = new Float32Array(BW * BH);
const drawing = document.querySelector('#drawing');
const stage = document.querySelector('#stage');
const picker = document.querySelector('#partPicker');
const globals = [...document.querySelectorAll('[data-global]')];
const partControls = [...document.querySelectorAll('[data-part]')];
let selected = 'tank';
let currentTab = 'global';
let drag;
let queued = false;
let toastTimer;
let state;

const get = id => document.getElementById(id);
const clamp = (value,min,max) => Math.max(min,Math.min(max,value));
const sq = x => x*x;
const colorOk = value => typeof value==='string' && /^#[a-f0-9]{6}$/i.test(value);
const kindOk = value => ['solid','dash','dot'].includes(value);
const tidy = value => Math.round(value * 10) / 10;
const escapeText = value => value.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const polyline = (a,b) => `M${tidy(a.x)},${tidy(a.y)}L${tidy(b.x)},${tidy(b.y)}`;

function sanitize(input) {
  const clean = {version:1,global:{...defaults},parts:{}};
  for (const [key, initial] of Object.entries(defaults)) {
    const value = input?.global?.[key];
    if (key in ranges && Number.isFinite(value)) clean.global[key] = clamp(value,...ranges[key]);
    else if (typeof initial === 'boolean' && typeof value === 'boolean') clean.global[key] = value;
    else if (['line','text','background'].includes(key) && colorOk(value)) clean.global[key] = value;
    else if (['style','leaderStyle'].includes(key) && kindOk(value)) clean.global[key] = value;
    else if (key === 'language' && ['en','zh'].includes(value)) clean.global[key] = value;
  }
  for (const part of parts) {
    const entry = input?.parts?.[part.id];
    if (!entry || typeof entry !== 'object') continue;
    const record = {};
    for (const [key,value] of Object.entries(entry)) {
      if (key in partRanges && Number.isFinite(value)) record[key] = clamp(value,...partRanges[key]);
      else if (['visible','label'].includes(key) && typeof value === 'boolean') record[key] = value;
      else if (key === 'color' && colorOk(value)) record[key] = value;
      else if (key === 'style' && kindOk(value)) record[key] = value;
    }
    if (Object.keys(record).length) clean.parts[part.id] = record;
  }
  return clean;
}

function styleFor(part) {
  return {...partDefaults,...state.parts[part.id]};
}

function strokeFor(part, style) {
  return style.color || (state.global.accents && hues[part.accent]) || state.global.line;
}

function point([x,y,z], view) {
  return {x:x*view.cx+y*view.sx,
    y:x*view.sx*view.sp-y*view.cx*view.sp-z*view.cp,
    z:x*view.sx*view.cp-y*view.cx*view.cp+z*view.sp};
}

function pieceOffset(part) {
  const placement = part.parent ? partById.get(part.parent) : part;
  const cfg = styleFor(placement);
  const amount = cfg.explode * state.global.explode;
  return placement.offset.map((value,i) => value*amount+cfg['xyz'[i]]);
}

function paneGeometry(part, offset) {
  const [x,y,z,span,direction] = part.pane;
  return [0,2.4].map(face => [[-1,-1],[1,-1],[1,1],[-1,1]].map(([side,vertical]) => [
    x+offset[0]+(direction ? face : side*span/2),
    y+offset[1]+(direction ? side*span/2 : face),
    z+offset[2]+vertical*67.8,
  ]));
}

function raster(a,b,c) {
  const dx1=b.x-a.x, dx2=c.x-a.x, dy1=b.y-a.y, dy2=c.y-a.y;
  const invArea = 1/(dx1*dy2-dx2*dy1);
  if (!Number.isFinite(invArea) || Math.abs(invArea)>1e4) return;
  const s = BUFFER_SCALE;
  const lowX = Math.max(0,Math.floor(Math.min(a.x,b.x,c.x)*s));
  const highX = Math.min(BW-1,Math.ceil(Math.max(a.x,b.x,c.x)*s));
  const lowY = Math.max(0,Math.floor(Math.min(a.y,b.y,c.y)*s));
  const highY = Math.min(BH-1,Math.ceil(Math.max(a.y,b.y,c.y)*s));
  const stepU = dy2*invArea/s;
  const stepV = -dy1*invArea/s;
  const bz=b.z-a.z, cz=c.z-a.z;
  for (let y=lowY;y<=highY;y++) {
    const py=(y+.5)/s-a.y, px=(lowX+.5)/s-a.x;
    let u=(px*dy2-py*dx2)*invArea, v=(dx1*py-dy1*px)*invArea;
    let index=y*BW+lowX;
    for (let x=lowX;x<=highX;x++,index++,u+=stepU,v+=stepV) {
      if (u<-.00001 || v<-.00001 || u+v>1.00001) continue;
      const z = a.z+bz*u+cz*v;
      if (z>depth[index]) depth[index]=z;
    }
  }
}

function edgePieces(a,b,tolerance) {
  const length = Math.hypot(a.x-b.x,a.y-b.y);
  if (length<.6) return [];
  const samples = Math.max(1,Math.ceil(length/2.2));
  const at = t => ({x:a.x+(b.x-a.x)*t,y:a.y+(b.y-a.y)*t,z:a.z+(b.z-a.z)*t});
  const segments=[];
  let begin = -1;
  for (let i=0;i<=samples;i++) {
    const p=at(i/samples);
    const col=clamp(Math.floor(p.x*BUFFER_SCALE),0,BW-1);
    const row=clamp(Math.floor(p.y*BUFFER_SCALE),0,BH-1);
    if (p.z >= depth[row*BW+col] - tolerance) {
      if (begin<0) begin=i;
    } else if (begin>=0) {
      if (i-begin>1) segments.push([at(begin/samples),at((i-1)/samples)]);
      begin=-1;
    }
  }
  if (begin>=0 && begin<samples) segments.push([at(begin/samples),b]);
  return segments;
}

function svgDash(style,width) {
  if (style==='dash') return ` stroke-dasharray="${Math.max(3.8,width*3.5)} ${Math.max(2.8,width*2.75)}"`;
  if (style==='dot') return ` stroke-dasharray="${width*.28} ${Math.max(3,width*2.8)}"`;
  return '';
}

function path(segments, color, width, style='solid', opacity=1) {
  if (!segments.length) return '';
  return `<path data-drawing="line" d="${segments.map(pair=>polyline(...pair)).join(' ')}" stroke="${color}" stroke-width="${tidy(width)}" opacity="${opacity}"${svgDash(style,width)}/>`;
}

function paint() {
  const g=state.global;
  const rad=Math.PI/180;
  const view={cx:Math.cos(g.yaw*rad),sx:Math.sin(g.yaw*rad),cp:Math.cos(g.pitch*rad),sp:Math.sin(g.pitch*rad)};
  const vx=view.sx*view.cp, vy=-view.cx*view.cp, vz=view.sp;
  const ghostWalls = new Set([vx>=0?'right':'left',vy<=0?'front':'rear']);
  const items=[];
  let loX=Infinity,hiX=-Infinity,loY=Infinity,hiY=-Infinity;
  function locate(p) {
    loX=Math.min(loX,p.x);
    hiX=Math.max(hiX,p.x);
    loY=Math.min(loY,p.y);
    hiY=Math.max(hiY,p.y);
    return p;
  }

  for (const part of parts) {
    const cfg=styleFor(part);
    if (!cfg.visible) continue;
    const shift=pieceOffset(part);
    const anchor=point(part.anchor.map((x,i)=>x+shift[i]),view);
    const item={part,cfg,anchor,panes:[],shapes:[],ink:[],candidate:null};
    if (part.pane) {
      item.panes=paneGeometry(part,shift).map(side=>side.map(p=>locate(point(p,view))));
    } else {
      const forms=part.section && g.cutaway ? part.section : part.geometry.map(shape=>['solid',shape]);
      for (const [side,[verts,faces,normals,edges]] of forms) {
        const projected=[];
        for (let j=0;j<verts.length;j+=3) {
          projected.push(locate(point([verts[j]+shift[0],verts[j+1]+shift[1],verts[j+2]+shift[2]],view)));
        }
        item.shapes.push({projected,faces,normals,edges,ghost:part.section && g.cutaway && ghostWalls.has(side)});
      }
    }
    items.push(item);
  }

  stage.style.backgroundColor=g.background;
  const background=`<rect width="${DW}" height="${DH}" fill="${g.background}"/>`;
  if (!items.length) {
    drawing.innerHTML=background;
    return;
  }
  const scale = g.zoom*Math.min((g.labels?664:950)/Math.max(1,hiX-loX),778/Math.max(1,hiY-loY));
  const originX=DW/2-(hiX+loX)*scale/2;
  const originY=DH/2-(hiY+loY)*scale/2;
  const screen = p => ({x:originX+p.x*scale,y:originY+p.y*scale,z:p.z});
  for (const item of items) {
    item.anchor=screen(item.anchor);
    item.panes=item.panes.map(side=>side.map(screen));
    for (const shell of item.shapes) shell.projected=shell.projected.map(screen);
  }
  depth.fill(-1e7);
  for (const {shapes} of items) for (const {projected,faces,ghost} of shapes) {
    if (ghost) continue;
    for (let j=0;j<faces.length;j+=3) raster(projected[faces[j]],projected[faces[j+1]],projected[faces[j+2]]);
  }

  const drawingParts = [];
  const clearParts = [];
  const tol = Math.max(1.15,4.4/scale);
  for (const item of items) {
    const {part,cfg,panes,shapes}=item;
    const color=strokeFor(part,cfg);
    const width=g.width*cfg.width;
    const kind=cfg.style||g.style;
    const solid=[], detail=[], soft=[];
    if (panes.length) {
      const [front,back]=panes;
      for (let j=0;j<4;j++) {
        solid.push(...edgePieces(front[j],front[(j+1)%4],tol*.75));
        detail.push(...edgePieces(back[j],back[(j+1)%4],tol*.75),...edgePieces(front[j],back[j],tol*.75));
      }
    }
    for (const {projected,normals,edges,ghost} of shapes) {
      const meets=new Float32Array(normals.length/3);
      for (let j=0;j<normals.length;j+=3) meets[j/3]=normals[j]*vx+normals[j+1]*vy+normals[j+2]*vz;
      for (let j=0;j<edges.length;j+=5) {
        const a=projected[edges[j]],b=projected[edges[j+1]],f=edges[j+2],k=edges[j+3];
        const outline=k<0 || (meets[f]<-1e-4 && meets[k]>1e-4) || (meets[k]<-1e-4 && meets[f]>1e-4);
        if (!outline && !edges[j+4]) continue;
        if (!outline && !ghost && meets[f]<-1e-4 && meets[k]<-1e-4) continue;
        (ghost?soft:outline?solid:detail).push(...edgePieces(a,b,ghost?tol*.65:tol));
      }
    }
    if (panes.length) {
      clearParts.push(path(solid,color,width*.83,kind,.57),path(detail,color,width*.65,kind,.35));
    } else {
      clearParts.push(path(soft,color,width*.72,cfg.style||'dash',.34));
      drawingParts.push(path(detail,color,width*.82,kind,.79),path(solid,color,width*1.25,kind));
    }
    item.ink = solid.length ? solid : detail;
  }

  const reference=[];
  if (g.guides && g.explode>.02) for (const xy of [[16,16],[184,144],[60,80]]) {
    const a=screen(point([...xy,-18*g.explode],view));
    const b=screen(point([...xy,184+182*g.explode],view));
    reference.push(...edgePieces(a,b,tol*.15).filter(([p,q])=>Math.hypot(p.x-q.x,p.y-q.y)>16));
  }

  const guides=path(reference,g.line,g.width*.72,'dash',.27);
  const labels=g.labels ? callouts(items) : '';
  drawing.innerHTML=background+`<g fill="none" stroke-linecap="round" stroke-linejoin="round">${guides}${clearParts.join('')}${drawingParts.join('')}</g>`+labels;
}

function labelY(items) {
  const low=54, high=DH-55;
  const gap=Math.min(40,(high-low)/Math.max(1,items.length-1));
  const positions=items.map(item=>clamp(item.anchor.y,low,high));
  for (let i=1;i<positions.length;i++) positions[i]=Math.max(positions[i],positions[i-1]+gap);
  if (positions.at(-1)>high) {
    positions[positions.length-1]=high;
    for (let i=positions.length-2;i>=0;i--) positions[i]=Math.min(positions[i],positions[i+1]-gap);
  }
  return positions;
}

function nearestInk(item) {
  if (item.part.id==='mist' || !item.ink.length) return item.anchor;
  let best=Infinity;
  let anchor=item.anchor;
  for (const [a,b] of item.ink) {
    const dx=b.x-a.x,dy=b.y-a.y;
    const t=clamp(((item.anchor.x-a.x)*dx+(item.anchor.y-a.y)*dy)/(dx*dx+dy*dy),0,1);
    const p={x:a.x+t*dx,y:a.y+t*dy};
    const distance=sq(p.x-item.anchor.x)+sq(p.y-item.anchor.y);
    if (distance<best) {
      best=distance;
      anchor=p;
    }
  }
  return anchor;
}

function callouts(items) {
  const g=state.global;
  const sides={left:[],right:[]};
  for (const item of items) if (item.cfg.label) {
    const p = nearestInk(item);
    if (p.x>=10 && p.x<=DW-10 && p.y>=15 && p.y<=DH-15) sides[item.part.side].push({...item,anchor:p});
  }
  const leaders=[], names=[];
  for (const [side,placed] of Object.entries(sides)) {
    const left=side==='left';
    const textX=left?20:DW-20;
    placed.sort((a,b)=>a.anchor.y-b.anchor.y);
    labelY(placed).forEach((y,i)=>{
      const {anchor,part,cfg}=placed[i];
      const lineColor=strokeFor(part,cfg);
      const active=currentTab==='part' && selected===part.id;
      const text=part[g.language];
      const columns=[...text].reduce((sum,char)=>sum+(/[\u3400-\u9fff]/.test(char)?16:char===' '?4:char===char.toUpperCase()?9.1:8),0);
      const endX=left?textX+columns+12:textX-columns-12;
      const end={x:endX,y};
      const bend={x:(endX*.42+anchor.x*.58),y};
      const name=escapeText(text);
      const d=polyline(end,bend)+`L${tidy(anchor.x)},${tidy(anchor.y)}`;
      leaders.push(`<path d="${d}" stroke="${lineColor}" fill="none" opacity="${active?.96:.51}" stroke-width="${g.leaderWidth}"${svgDash(g.leaderStyle,g.leaderWidth)}/><circle cx="${tidy(anchor.x)}" cy="${tidy(anchor.y)}" r="${part.id==='mist'?3:2.05}" fill="${lineColor}"/>`);
      names.push(`<g class="callout" data-id="${part.id}" tabindex="0" role="button" aria-label="${escapeText(part.zh)}"><rect x="${tidy(left?12:DW-28-columns)}" y="${tidy(y-13)}" width="${tidy(columns+16)}" height="26" rx="2" fill="${g.background}" fill-opacity=".9"/><text x="${textX}" y="${tidy(y+5)}" text-anchor="${left?'start':'end'}" fill="${g.text}" font-weight="${active?700:part.id==='mist'?620:470}">${name}</text></g>`);
    });
  }
  return `<g stroke-linejoin="round" stroke-linecap="round">${leaders.join('')}</g><g font-family="-apple-system, BlinkMacSystemFont, Segoe UI, Arial, sans-serif" font-size="17">${names.join('')}</g>`;
}

function setControl(control,value) {
  if (control.type==='checkbox') control.checked=value;
  else if (control.value!==String(value)) control.value=value;
  if (control.type==='range') control.style.setProperty('--fraction', (value-control.min)/(control.max-control.min));
}

function sync() {
  const g=state.global;
  for (const control of globals) setControl(control,g[control.dataset.global]);
  for (const key of ['yaw','pitch','zoom','explode','width','leaderWidth']) {
    get(key+'Read').textContent=['yaw','pitch'].includes(key) ? `${Math.round(g[key])}°`
      : ['zoom','explode'].includes(key) ? `${Math.round(g[key]*100)}%` : g[key].toFixed(2);
  }
  for (const button of document.querySelectorAll('[data-view]')) {
    const [yaw,pitch]=viewAngles[button.dataset.view];
    button.setAttribute('aria-pressed',String(yaw===g.yaw && pitch===g.pitch));
  }
  const part=partById.get(selected);
  const cfg=styleFor(part);
  picker.value=selected;
  get('inheritColor').checked=!cfg.color;
  for (const control of partControls) {
    const key=control.dataset.part;
    setControl(control,key==='color'?strokeFor(part,cfg):cfg[key]);
    if (key==='color') control.disabled=!cfg.color;
  }
  get('partPlacement').disabled=Boolean(part.parent);
  get('partNote').hidden=!part.parent;
  for (const key of ['width','explode','x','y','z']) {
    const out='part'+key[0].toUpperCase()+key.slice(1)+'Read';
    get(out).textContent=key==='width'||key==='explode' ? cfg[key].toFixed(2)+'×' : cfg[key]+' mm';
  }
}

function redraw() {
  if (queued) return;
  queued=true;
  requestAnimationFrame(()=>{
    queued=false;
    sync();
    paint();
    try { localStorage.setItem(STORAGE,JSON.stringify(state)); } catch {}
  });
}

function setTab(tab) {
  currentTab=tab;
  for (const name of ['global','part']) {
    get(name+'Tab').setAttribute('aria-selected',String(name===tab));
    get(name+'Panel').hidden=name!==tab;
  }
  redraw();
}

function pickPart(id) {
  if (!partById.has(id)) return;
  selected=id;
  setTab('part');
}

function message(text) {
  const status=get('toast');
  status.textContent=text;
  status.hidden=false;
  clearTimeout(toastTimer);
  toastTimer=setTimeout(()=>status.hidden=true,3500);
}

function saveFile(name,contents,mime) {
  const link=document.createElement('a');
  const url=URL.createObjectURL(new Blob([contents],{type:mime}));
  link.href=url;
  link.download=name;
  link.click();
  setTimeout(()=>URL.revokeObjectURL(url),2000);
}

function updatePart(key,value) {
  state.parts[selected]??={};
  if (value==='') delete state.parts[selected][key];
  else state.parts[selected][key]=value;
  redraw();
}

function controlValue(control) {
  if (control.type==='range') return Number(control.value);
  if (control.type==='checkbox') return control.checked;
  return control.value;
}

try { state=sanitize(JSON.parse(localStorage.getItem(STORAGE))); }
catch { state=sanitize(null); }
for (const part of parts) {
  const option=document.createElement('option');
  option.value=part.id;
  option.textContent=part.zh+' · '+part.en;
  picker.append(option);
}

for (const control of globals) {
  control.addEventListener('input',()=>{
    state.global[control.dataset.global]=controlValue(control);
    redraw();
  });
}
for (const control of partControls) {
  control.addEventListener('input',()=>updatePart(control.dataset.part,controlValue(control)));
}
get('inheritColor').addEventListener('input',event=>updatePart('color',event.target.checked?'':strokeFor(partById.get(selected),styleFor(partById.get(selected)))));
get('globalTab').addEventListener('click',()=>setTab('global'));
get('partTab').addEventListener('click',()=>setTab('part'));
picker.addEventListener('change',()=>pickPart(picker.value));
get('resetPart').addEventListener('click',()=>{delete state.parts[selected];redraw();message('已恢复此零件的默认设置');});
get('resetAll').addEventListener('click',()=>{state=sanitize(null);redraw();message('已恢复默认设置');});
get('resetView').addEventListener('click',()=>{
  const {yaw,pitch,zoom}=defaults;
  Object.assign(state.global,{yaw,pitch,zoom});
  redraw();
});
for (const button of document.querySelectorAll('[data-view]')) button.addEventListener('click',()=>{
  [state.global.yaw,state.global.pitch]=viewAngles[button.dataset.view];
  redraw();
});

get('fullScreen').addEventListener('click',async()=>{
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.querySelector('.viewer').requestFullscreen();
  } catch { message('当前窗口无法进入全屏'); }
});
get('copySettings').addEventListener('click',async()=>{
  const payload=JSON.stringify(state,null,2);
  try {
    await navigator.clipboard.writeText(payload);
    message('已复制 JSON 设置，可直接粘贴到聊天');
  } catch {
    saveFile('air-elsewhere-settings.json',payload,'application/json');
    message('已下载 JSON 设置');
  }
});
get('saveSettings').addEventListener('click',()=>saveFile('air-elsewhere-settings.json',JSON.stringify(state,null,2),'application/json'));
get('loadSettings').addEventListener('click',()=>get('settingsFile').click());
get('settingsFile').addEventListener('change',async event=>{
  const file=event.target.files[0];
  if (!file) return;
  try {
    const value=JSON.parse(await file.text());
    if (value?.version!==1 || !value.global || typeof value.global!=='object') throw new Error('wrong settings file');
    state=sanitize(value);
    redraw();
    message('已导入设置');
  } catch { message('无法读取此文件。请选择编辑器导出的 JSON 设置。'); }
  event.target.value='';
});
get('saveSvg').addEventListener('click',()=>{
  const clone=drawing.cloneNode(true);
  clone.removeAttribute('id');
  clone.setAttribute('xmlns','http://www.w3.org/2000/svg');
  clone.setAttribute('width','2320');
  clone.setAttribute('height','1800');
  for (const node of clone.querySelectorAll('[data-id]')) {
    for (const attr of ['class','role','aria-label','tabindex','data-id']) node.removeAttribute(attr);
  }
  saveFile('air-elsewhere-exploded.svg',clone.outerHTML,'image/svg+xml;charset=utf-8');
  message('已导出当前图面的 SVG');
});

drawing.addEventListener('pointerdown',event=>{
  if (event.button!==0 || event.target.closest('.callout')) return;
  drag={id:event.pointerId,x:event.clientX,y:event.clientY,yaw:state.global.yaw,pitch:state.global.pitch};
  drawing.classList.add('dragging');
  drawing.setPointerCapture(event.pointerId);
});
drawing.addEventListener('pointermove',event=>{
  if (drag?.id!==event.pointerId) return;
  const yaw=drag.yaw+(event.clientX-drag.x)*.42;
  state.global.yaw=Math.round((((yaw+180)%360)+360)%360-180);
  state.global.pitch=Math.round(clamp(drag.pitch-(event.clientY-drag.y)*.38,...ranges.pitch));
  redraw();
});
function endDrag(event) {
  if (event.pointerId!==drag?.id) return;
  drag=null;
  drawing.classList.remove('dragging');
}
drawing.addEventListener('pointerup',endDrag);
drawing.addEventListener('pointercancel',endDrag);
drawing.addEventListener('lostpointercapture',endDrag);
drawing.addEventListener('wheel',event=>{
  event.preventDefault();
  state.global.zoom=clamp(Math.round(state.global.zoom*Math.exp(-event.deltaY*.0015)*100)/100,...ranges.zoom);
  redraw();
},{passive:false});
drawing.addEventListener('click',event=>{
  const mark=event.target.closest('.callout');
  if (mark) pickPart(mark.dataset.id);
});
drawing.addEventListener('keydown',event=>{
  if (['Enter',' '].includes(event.key)) {
    const mark=event.target.closest('.callout');
    if (mark) {event.preventDefault();pickPart(mark.dataset.id);}
  }
});
redraw();
