const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const root = path.resolve(__dirname, '../../..');
const project = path.join(root, 'sites/air-elsewhere-exploded/dist');
const output = path.join(__dirname, 'vectors');
fs.mkdirSync(output, {recursive:true});

const preset = JSON.parse(fs.readFileSync(path.join(root,'outputs/Air_Elsewhere_Film/Air Elsewhere - 动画分镜与图面预设.json'),'utf8'));
const cameraBase = preset.global;
const top = preset.production.sequence.find(shot => shot.view==='top');
const topOffsets = top.explodedOffsetsMm;
const cornerSpread = top.cornerClipSpreadMm;

function adapt(source, search, replacement) {
  assert(source.includes(search), `CAD renderer contract changed: ${search}`);
  return source.replace(search,replacement);
}

let source = fs.readFileSync(path.join(project,'editor.js'),'utf8');
for (const [before,after] of [
  ['const DW = 1160;', 'const DW = 1500;'],
  ['const BW = 580;', 'const BW = 750;'],
  ['return placement.offset.map((value,i) => value*amount+cfg[\'xyz\'[i]]);',
   `const target=topOffsets[placement.id] || placement.offset;
    return placement.offset.map((value,i) => (value+(target[i]-value)*shot.plan)*amount+cfg['xyz'[i]]);`],
  ['const projected=[];', `const projected=[];
    const spread=part.id==='corners'?shot.plan*cornerSpread*g.explode:0;
    const cornerX=Math.sign(verts[0]-100)*spread;
    const cornerY=Math.sign(verts[1]-80)*spread;`],
  ['verts[j]+shift[0],verts[j+1]+shift[1],verts[j+2]+shift[2]',
   'verts[j]+shift[0]+cornerX,verts[j+1]+shift[1]+cornerY,verts[j+2]+shift[2]'],
  ['const scale = g.zoom*Math.min((g.labels?664:950)/Math.max(1,hiX-loX),778/Math.max(1,hiY-loY));',
   `const fit=Math.min(795/Math.max(1,hiX-loX),745/Math.max(1,hiY-loY));
    fittedCamera={scale:fit,midX:(hiX+loX)/2,midY:(hiY+loY)/2};
    const camera=shot.camera || {...fittedCamera,scale:shot.fixedScale??fit};
    const scale=camera.scale;`],
  ['const originX=DW/2-(hiX+loX)*scale/2;', 'const originX=DW/2-camera.midX*scale;'],
  ['const originY=DH/2-(hiY+loY)*scale/2;', 'const originY=DH/2-camera.midY*scale;'],
  ['if (g.guides && g.explode>.02)', 'if (g.guides && g.explode>.02 && shot.plan<.999)'],
  ['const guides=path(reference,g.line,g.width*.72,\'dash\',.27);',
   "const guides=path(reference,g.line,g.width*.72,'dash',.27*Math.min(1,g.explode*1.7)*(1-shot.plan));"],
  ['g.labels ? callouts(items)', 'shot.labels>0 ? callouts(items,originX+loX*scale,originX+hiX*scale)'],
  ['function callouts(items)', 'function callouts(items,inkLeft,inkRight)'],
  ['sides[item.part.side].push', "sides[(shot.plan>.999 && ({feather:'left',breadboard:'left',floorLeft:'right'}[item.part.id])) || item.part.side].push"],
  ['const textX=left?20:DW-20;', 'const textX=left?inkLeft-70:inkRight+70;'],
  ['const endX=left?textX+columns+12:textX-columns-12;', 'const endX=left?textX+10:textX-10;'],
  ['(endX*.42+anchor.x*.58)', '(endX*.62+anchor.x*.38)'],
  ["${left?'start':'end'}", "${left?'end':'start'}"],
  ['leaders.push(`<path d=', 'leaders.push(`<g data-film-part="${part.id}"><path d='],
  ['r="${part.id===\'mist\'?3:2.05}" fill="${lineColor}"/>`);', 'r="${part.id===\'mist\'?3:2.05}" fill="${lineColor}"/></g>`);'],
  ['<g font-family="-apple-system, BlinkMacSystemFont, Segoe UI, Arial, sans-serif" font-size="17">', '<g data-film-labels="true">'],
]){
  source=adapt(source,before,after);
}

const nodes=new Map();
function get(id) {
  if(!nodes.has(id)) nodes.set(id,{
    style:{setProperty(){}},addEventListener(){},setAttribute(){},append(){},
  });
  return nodes.get(id);
}
const document={
  querySelector(s){return get(s.replace('#',''));},
  querySelectorAll(){return [];},
  getElementById:get,
  createElement(){return {};},
};
const ctx=vm.createContext({
  window:{}, document, localStorage:{getItem(){return null;}},
  requestAnimationFrame(){},console,topOffsets,cornerSpread,
  fittedCamera:null,
});
vm.runInContext(fs.readFileSync(path.join(project,'model.js'),'utf8'),ctx);
vm.runInContext(source,ctx);

const poses={
  axon:[cameraBase.yaw,cameraBase.pitch],
  front:[0,0],
  left:[-90,0],
  top:[0,90],
};
const titles={axon:'Axonometric View',front:'Front View',left:'Left View',top:'Top View'};
const fps=24;
const duration=29.5;
const frameCount=duration*fps;
const expectedLabelCount=31;
const firstLabelSpacing=2/fps;
const firstLabelFade=.16;
const firstRevealLength=(expectedLabelCount-1)*firstLabelSpacing+firstLabelFade;
const ease=t=>t*t*(3-2*t);
const quint=t=>t*t*t*(t*(t*6-15)+10);
const f=(t,a,b)=>Math.max(0,Math.min(1,(t-a)/(b-a)));
const mix=(a,b,t)=>a+(b-a)*t;
const between=(a,b,t)=>a.map((value,i)=>mix(value,b[i],t));
const rounded=n=>Math.round(n*1e5)/1e5;
const blendCamera=(a,b,t)=>({
  midX:mix(a.midX,b.midX,t),
  midY:mix(a.midY,b.midY,t),
  scale:mix(a.scale,b.scale,t),
});

function paint(shot){
  ctx.shot=shot;
  ctx.frameSettings={...preset,global:{...cameraBase,explode:shot.explode,yaw:shot.yaw,pitch:shot.pitch}};
  vm.runInContext('state=sanitize(frameSettings);state.global.pitch=shot.pitch;paint()',ctx);
  return get('drawing').innerHTML;
}
paint({yaw:poses.axon[0],pitch:poses.axon[1],explode:0,labels:0,plan:0});
const closed={...ctx.fittedCamera,scale:ctx.fittedCamera.scale*.70};
paint({yaw:poses.axon[0],pitch:poses.axon[1],explode:1,labels:0,plan:0});
const opened={...ctx.fittedCamera};
paint({yaw:poses.top[0],pitch:poses.top[1],explode:0,labels:0,plan:1});
const closedTop={...ctx.fittedCamera,scale:closed.scale};
paint({yaw:poses.top[0],pitch:poses.top[1],explode:1,labels:0,plan:1});
const openedTop={...ctx.fittedCamera};

const stops = [
  {name:'axon',in:4.15,titleIn:7.00,out:8.50},
  {name:'front',in:13.10,titleIn:13.26,out:15.10},
  {name:'left',in:17.50,titleIn:17.66,out:19.50},
  {name:'top',in:22.50,titleIn:22.66,out:duration+1},
];
const [axonStop,frontStop,leftStop,topStop]=stops;
const reassemblyEnd=11;
const topExplosionStart=24.5;
const topExplosionEnd=27.35;

function frameAt(t) {
  const visible=stops.find(p=>t>=p.in&&t<p.out);
  let yaw,pitch,explode=0,plan=0,camera=null;
  if(t<reassemblyEnd){
    [yaw,pitch]=poses.axon;
    explode=quint(f(t,1.0,axonStop.in))*(1-quint(f(t,axonStop.out,reassemblyEnd)));
    camera=blendCamera(closed,opened,explode);
  } else if(t<frontStop.in){
    [yaw,pitch]=between(poses.axon,poses.front,ease(f(t,reassemblyEnd,frontStop.in)));
  } else if(t<frontStop.out){
    [yaw,pitch]=poses.front;
  } else if(t<leftStop.in){
    [yaw,pitch]=between(poses.front,poses.left,ease(f(t,frontStop.out,leftStop.in)));
  } else if(t<leftStop.out){
    [yaw,pitch]=poses.left;
  } else if(t<topStop.in){
    [yaw,pitch]=between(poses.left,poses.top,ease(f(t,leftStop.out,topStop.in)));
  } else {
    [yaw,pitch]=poses.top;
    plan=1;
    explode=quint(f(t,topExplosionStart,topExplosionEnd));
    camera=blendCamera(closedTop,openedTop,explode);
  }
  const fadeOut=visible ? 1-ease(f(t,visible.out-.34,visible.out)) : 0;
  const stagger=visible===axonStop ? Math.min(t-axonStop.in,firstRevealLength) : null;
  const labels=visible===axonStop ? fadeOut : ease(f(t,topExplosionEnd,topExplosionEnd+.36));
  const titleOpacity=visible ? ease(f(t,visible.titleIn,visible.titleIn+.32))*fadeOut : 0;
  return {
    yaw:rounded(yaw),pitch:rounded(pitch),explode:rounded(explode),labels:rounded(labels),plan:rounded(plan),
    camera,
    fixedScale:closed.scale,
    stagger,
    titleOpacity:rounded(titleOpacity),
    title:titleOpacity>0?titles[visible.name]:'',
  };
}

function readLabels(tree,shot){
  const labelIndex=tree.indexOf('<g data-film-labels="true">');
  if(labelIndex===-1)return {geometry:tree,labels:[]};
  const labels=[];
  for(const match of tree.slice(labelIndex).matchAll(/<g class="callout" data-id="([^"]+)"[^>]*><rect[^>]*\/><text x="([^"]+)" y="([^"]+)" text-anchor="(end|start)" fill="([^"]+)" font-weight="[^"]+">([^<]+)<\/text>/g)){
    const [,id,x,y,anchor,color,encoded]=match;
    const text=encoded.replaceAll('&quot;','"').replaceAll('&gt;','>').replaceAll('&lt;','<').replaceAll('&amp;','&');
    labels.push({id,x:Number(x),y:Number(y),right:anchor==='end',text,color});
  }
  assert.equal(labels.length,expectedLabelCount);
  labels.sort((a,b)=>a.y-b.y || a.x-b.x);

  for(const [index,label] of labels.entries()){
    const start=index*firstLabelSpacing;
    const reveal=shot.stagger===null ? 1 : ease(f(shot.stagger,start,start+firstLabelFade));
    label.opacity=rounded(reveal*shot.labels);
  }
  const opacityById=new Map(labels.map(({id,opacity})=>[id,opacity]));
  const geometry=tree.slice(0,labelIndex).replace(/<g data-film-part="([^"]+)">([\s\S]*?)<\/g>/g,(_,id,content)=>{
    assert(opacityById.has(id),`Missing label for leader ${id}`);
    const opacity=opacityById.get(id);
    return opacity===1 ? content : opacity>0 ? `<g opacity="${opacity}">${content}</g>` : '';
  });
  return {geometry,labels:labels.filter(label=>label.opacity>0)};
}

const unique=new Map();
const assets=[];
const frames=[];
for(let i=0;i<frameCount;i++){
  const shot=frameAt(i/fps);
  const signature=JSON.stringify(shot);
  if(!unique.has(signature)){
    const {geometry,labels}=readLabels(paint(shot),shot);
    const asset=assets.length;
    const file=`frame-${String(asset).padStart(4,'0')}.svg`;
    const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="3360" height="2016" viewBox="0 0 1500 900">${geometry}</svg>`;
    fs.writeFileSync(path.join(output,file),svg);
    unique.set(signature,asset);
    assets.push({file,labels,titleOpacity:shot.titleOpacity,title:shot.title});
  }
  frames.push(unique.get(signature));
}
const assetAt=t=>assets[frames[Math.round(t*fps)]];
assert.equal(assetAt(0).labels.length,0);
assert(assetAt(4.5).labels.length<assetAt(5.5).labels.length);
assert.equal(assetAt(6.92).titleOpacity,0);
assert(assetAt(6.92).labels.every(label=>label.opacity===1));
for(const stop of stops){
  assert(assets.some(v=>v.title===titles[stop.name] && v.titleOpacity===1));
}
assert(frameAt(9.5).explode>0 && frameAt(9.5).explode<1);
for(let frame=reassemblyEnd*fps;frame<=topExplosionStart*fps;frame++){
  assert.equal(frameAt(frame/fps).explode,0);
  assert.equal(assets[frames[frame]].labels.length,0);
}
assert.deepEqual([frameAt(14).yaw,frameAt(14).pitch],poses.front);
assert.deepEqual([frameAt(18.5).yaw,frameAt(18.5).pitch],poses.left);
assert.deepEqual([frameAt(23.5).yaw,frameAt(23.5).pitch],poses.top);
assert.deepEqual([frameAt(26).yaw,frameAt(26).pitch],poses.top);
assert(frameAt(26).explode>0 && frameAt(26).explode<1);
assert.equal(assetAt(26).labels.length,0);
assert.equal(frameAt(28.5).explode,1);
assert.equal(assetAt(28.5).labels.length,expectedLabelCount);
fs.writeFileSync(path.join(__dirname,'manifest.json'),JSON.stringify({fps,frameCount,frames,assets}));
console.log(`${frameCount} frames at ${fps} fps, ${assets.length} vector frames, four Repo captions`);
