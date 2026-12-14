const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const withStableEdges = require('../linework/stable_edges.cjs');

const here = __dirname;
const root = path.resolve(here, '../../..');
const site = path.join(root, 'sites/air-elsewhere-exploded/dist');
const file = path.join(root, 'work/roof_v6/验证记录/尺寸与配合检查_V6.json');
const design = JSON.parse(fs.readFileSync(file)).laser_data;
const fps = 24;
const nframes = 24 * fps;
const output=process.argv[2]||'preview';
const stable=output==='v2-stable';
const lensIDs = ['laser1', 'laser2', 'laser3'];
const mirrorIDs = ['mirror3', 'mirror2', 'mirror1'];
const wetIDs = ['tank', 'tankLid', 'mist', 'platform'];
const ink = '#263138';
const red = '#b62343';
const water = '#247482';
const cool = '#4166b5';
const paper = '#fbfbfa';
const typeSize = Object.freeze({main:43, annotation:36});

function adapt(input, before, after) {
  assert(input.includes(before), 'CAD renderer changed: '+before);
  return input.replace(before, after);
}

let js = fs.readFileSync(path.join(site, 'editor.js'), 'utf8');
for (const [before, after] of [
  ['const DW = 1160;', 'const DW = 1920;'],
  ['const DH = 900;', 'const DH = 1080;'],
  ['const BW = 580;', stable ? 'const BW = 1920;' : 'const BW = 960;'],
  ['const BH = 450;', stable ? 'const BH = 1080;' : 'const BH = 540;'],
  ['const depth = new Float32Array(BW * BH);',
   'const assemblyDepth = new Float32Array(BW*BH), detailDepth = new Float32Array(BW*BH); let depth=assemblyDepth;'],
  ['const scale = g.zoom*Math.min((g.labels?664:950)/Math.max(1,hiX-loX),778/Math.max(1,hiY-loY));',
   'const scale=shot.scale, target=point(shot.target,view);'],
  ['const originX=DW/2-(hiX+loX)*scale/2;', 'const originX=shot.x-target.x*scale;'],
  ['const originY=DH/2-(hiY+loY)*scale/2;', 'const originY=shot.y-target.y*scale; projection=[originX,originY,scale];'],
  ['depth.fill(-1e7);','depth=assemblyDepth; depth.fill(-1e7);'],
  ['const drawingParts = [];',
   'depth=detailDepth; depth.fill(-1e7); for(const item of items) if(shot.focus[item.part.id]>.03) { for(const {projected,faces,ghost} of item.shapes) if(!ghost) for(let j=0;j<faces.length;j+=3) raster(projected[faces[j]],projected[faces[j+1]],projected[faces[j+2]]); } const topInk=[]; const drawingParts=[];'],
  ['const color=strokeFor(part,cfg);',
   'const bright=shot.focus[part.id]>.03; depth=bright ? detailDepth : assemblyDepth; const color=strokeFor(part,cfg);'],
  ['drawingParts.push(path(detail,color,width*.82,kind,.79),path(solid,color,width*1.25,kind));',
   '(bright ? topInk : drawingParts).push(path(detail,color,width*.82,kind,.79),path(solid,color,width*1.25,kind));'],
  ["${drawingParts.join('')}</g>", "${drawingParts.join('')}${topInk.join('')}</g>"],
  ['background+\x60<g fill="none"', 'background+\x60<g clip-path="url(#art-frame)" fill="none"'],
]) {
  js=adapt(js,before,after);
}

if(stable) {
  js=withStableEdges(js);
  js=adapt(js,'if(shot.focus[item.part.id]>.03) { for(const {projected,faces,ghost}',
    'if(revealParts.has(item.part.id)) { for(const {projected,faces,ghost}');
  js=adapt(js,'const bright=shot.focus[part.id]>.03; depth=bright ? detailDepth : assemblyDepth; const color=strokeFor(part,cfg);',
    'const f=clamp((shot.focus[part.id]||0)/.24,0,1); const reveal=f*f*(3-2*f);'+
    'for(const [bright,visibility] of [[false,1-reveal],[true,reveal]]) { if(visibility<.002) continue;'+
    'depth=bright ? detailDepth : assemblyDepth; const color=strokeFor(part,cfg);');
  js=adapt(js,'path(solid,color,width*.83,kind,.57),path(detail,color,width*.65,kind,.35)',
    'path(solid,color,width*.83,kind,.57*visibility),path(detail,color,width*.65,kind,.35*visibility)');
  js=adapt(js,"path(soft,color,width*.72,cfg.style||'dash',.34)",
    "path(soft,color,width*.72,cfg.style||'dash',.34*visibility)");
  js=adapt(js,'path(detail,color,width*.82,kind,.79),path(solid,color,width*1.25,kind));\n    }\n    item.ink = solid.length ? solid : detail;',
    'path(detail,color,width*.82,kind,.79*visibility),path(solid,color,width*1.25,kind,visibility));\n    }\n    item.ink = solid.length ? solid : detail;\n    }');
}

function element() {
  return {style:{setProperty(){}}, addEventListener(){}, setAttribute(){}, append(){}};
}
const elements = new Map();
function get(id) {
  if(!elements.has(id)) elements.set(id,element());
  return elements.get(id);
}
const context = vm.createContext({
  window:{}, console, localStorage:{}, requestAnimationFrame(){},
  projection:null,
  revealParts:new Set([...lensIDs,...mirrorIDs,...wetIDs,'diffuser']),
  document:{querySelector:s=>get(s.slice(1)),querySelectorAll:()=>[],getElementById:get,createElement:element},
});
vm.runInContext(fs.readFileSync(path.join(site,'model.js'),'utf8'),context);
vm.runInContext(js,context);
const parts=context.window.AIR_PARTS;
assert.equal(parts.length,31);
assert.deepEqual(design.map(spec=>spec.id),['L1','L2','L3']);

const clamp=t=>Math.min(1,Math.max(0,t));
const mix=(a,b,w)=>a+(b-a)*w;
function fade(t,start,end) {
  const p=clamp((t-start)/(end-start));
  return p*p*(3-2*p);
}
function tone(a,b,w) {
  return '#'+[1,3,5].map(i=>Math.round(mix(parseInt(a.slice(i,i+2),16),parseInt(b.slice(i,i+2),16),w)).toString(16).padStart(2,'0')).join('');
}
const lerp=(a,b,w)=>a.map((value,i)=>mix(value,b[i],w));

// The intended L1/L2/L3 targets are the upper, middle and lower mirror.
// Draw the neutral-pose reflection down to the lower chamber, as an illustration.
const paths=design.map(({lens_mm,target_mm})=>{
  const incident=target_mm.map((value,i)=>value-lens_mm[i]);
  const reflected=[incident[0],-incident[1],incident[2]];
  const limits=[(50-target_mm[2])/reflected[2]];
  if(reflected[0]!==0) limits.push(((reflected[0]>0?190:10)-target_mm[0])/reflected[0]);
  if(reflected[1]!==0) limits.push(((reflected[1]>0?146:14)-target_mm[1])/reflected[1]);
  return {lens:lens_mm,hit:target_mm,end:target_mm.map((value,i)=>value+reflected[i]*Math.min(...limits))};
});
const atomizer=[148,91,56.5];
const mistOutlet=[148,91,160];

function scene(t) {
  const optics=fade(t,5.82,7.20)*(1-fade(t,11.02,12.72));
  const wet=fade(t,11.02,12.80)*(1-fade(t,16.25,18.10));
  const all=fade(t,17.65,20.95);
  const rayOn=[2.04,3.36,4.68].map(start=>fade(t,start,start+.23));
  const dryAlign=1-fade(t,11.12,11.72);
  const final=fade(t,17.27,18.07);
  const focus={};
  lensIDs.forEach((id,i)=>{focus[id]=rayOn[i]*dryAlign*.87+final*.47;});
  mirrorIDs.forEach((id,i)=>{focus[id]=rayOn[i]*dryAlign*.87+final*.66;});
  wetIDs.forEach(id=>{focus[id]=wet*(id==='platform'?.52:.93)+final*.21;});
  focus.diffuser=final*.69;
  const front=lerp([100,80,119],[77,82,154],optics);
  return {
    t,optics,wet,all,final,rayOn,dryAlign,focus,
    yaw:-35+7*fade(t,0,5.8)-19*optics+8*wet-4*final,
    pitch:14+4*optics+7*wet,
    scale:3.18+.94*optics+1.17*wet,
    target:lerp(front,[117,90,103],wet),
    x:970+59*wet,y:440+37*optics+15*wet,
  };
}

let lastModelKey, lastModel;
function model(s) {
  const key=JSON.stringify([s.yaw,s.pitch,s.scale,s.target,s.x,s.y,s.focus,s.wet,s.optics,s.final]);
  if(key===lastModelKey) return lastModel;
  const focus=Math.max(s.wet*.82,s.optics,s.final*.28);
  const neutral=tone('#30393f','#858d91',focus);
  const settings=Object.fromEntries(parts.map(part=>{
    const strength=s.focus[part.id]||0;
    const hue=wetIDs.includes(part.id)?water:part.id==='diffuser'?cool:lensIDs.includes(part.id)?red:'#28626b';
    return [part.id,{color:tone(neutral,hue,strength),width:1+strength*.22}];
  }));
  context.shot=s;
  context.settings={global:{background:paper,line:ink,width:1.68,explode:0,yaw:s.yaw,pitch:s.pitch,labels:false,accents:false,guides:false,cutaway:true},parts:settings};
  vm.runInContext('state=sanitize(settings);paint()',context);
  const [x,y,scale]=context.projection;
  const yaw=s.yaw*Math.PI/180, pitch=s.pitch*Math.PI/180;
  const cos=Math.cos(yaw),sin=Math.sin(yaw),c=Math.cos(pitch),p=Math.sin(pitch);
  lastModelKey=key;
  lastModel={
    art:get('drawing').innerHTML.replace('<rect width="1920" height="1080" fill="'+paper+'"/>',''),
    project:([a,b,z])=>[x+scale*(a*cos+b*sin),y+scale*((a*sin-b*cos)*p-z*c)],
  };
  return lastModel;
}

const n=x=>Number(x).toFixed(2);
const points=list=>list.map(([x,y])=>n(x)+','+n(y)).join(' ');
function tag(name, attributes) {
  return '<'+name+' '+Object.entries(attributes).map(([key,value])=>key+'="'+value+'"').join(' ')+'/>';
}
const line=(coords,stroke,width,opacity,extras={})=>tag('polyline',{
  points:points(coords),stroke,'stroke-width':width,opacity:n(opacity),fill:'none',...extras});
const dot=([cx,cy],r,fill,opacity)=>tag('circle',{cx:n(cx),cy:n(cy),r,fill,opacity:n(opacity)});
const haze=([cx,cy],rx,ry,opacity)=>tag('ellipse',{cx:n(cx),cy:n(cy),rx:n(rx),ry:n(ry),fill:'url(#haze)',opacity:n(opacity)});

function hull(coords) {
  const sorted=[...coords].sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
  const chain=a=>{
    const stack=[];
    for(const p of a) {
      while(stack.length>1) {
        const b=stack.at(-1), c=stack.at(-2);
        if((b[0]-c[0])*(p[1]-c[1])-(b[1]-c[1])*(p[0]-c[0])>0) break;
        stack.pop();
      }
      stack.push(p);
    }
    return stack.slice(0,-1);
  };
  return chain(sorted).concat(chain(sorted.reverse()));
}

function composition(s, project) {
  const t=s.t;
  const text=[];
  const bounds=[10,190].flatMap(x=>[12,147].flatMap(y=>[48,188].map(z=>project([x,y,z]))));
  const defs='<defs><clipPath id="art-frame"><rect width="1920" height="923"/></clipPath>'
    +'<clipPath id="inner-volume">'+tag('polygon',{points:points(hull(bounds))})+'</clipPath>'
    +'<radialGradient id="haze"><stop stop-color="#8eabb9" stop-opacity=".76"/><stop offset=".5" stop-color="#a5bbc6" stop-opacity=".47"/><stop offset="1" stop-color="#adbfcb" stop-opacity="0"/></radialGradient></defs>';
  const behind=[];
  const over=[];
  const mist=[];
  function vis(start,end,offStart,offEnd) { return fade(t,start,end)*(1-fade(t,offStart,offEnd)); }
  function words(value,x,y,style,fill,opacity,alignment='center') {
    if(opacity>.003) text.push({value,x,y,size:typeSize[style],fill,opacity,alignment});
  }
  function subtitle(value,alpha) { words(value,960,994,'main',ink,alpha); }

  // The rising layer stays inside the chamber. The same plume spreads toward the
  // dry side at the end, where the real test showed the reflected red light.
  const rising=vis(13.26,14.62,16.37,17.86);
  const mistStrength=Math.max(rising*.78,s.all);
  if(mistStrength>.003) {
    if(rising>.003) {
      for(let i=0;i<7;i++) {
        const u=((t-13.25)*.43+i/7)%1;
        if(u<0) continue;
        const travel=28+91*fade(t,13.65,15.75);
        mist.push(haze(project([148+3*Math.sin(i+t*1.44),91+4*Math.sin(i*1.7),61+u*travel]),
          s.scale*(8+u*8),s.scale*(9+u*9),rising*.39*Math.sin(Math.PI*u)));
      }
    }
    for(let i=0;i<11;i++) {
      const u=((t-14.12)*.26+i/11)%1;
      if(u<0) continue;
      const reach=mix(.20,1,s.all);
      const emission=s.all>.01?mistOutlet:[148,91,mix(78,158,fade(t,14.1,15.82))];
      const center=[emission[0]-112*u*reach,emission[1]+13*Math.sin(i*1.63),emission[2]-95*u*(.35+.65*s.all)+8*Math.sin(i*2.1+t)];
      mist.push(haze(project(center),s.scale*(12+31*u*reach),s.scale*(8+8*u),mistStrength*.46*Math.sin(Math.PI*u)));
    }
  }
  if(s.final>.003) {
    const diffuser=[[16,20,48],[101,20,48],[101,143,48],[16,143,48]];
    behind.push(tag('polygon',{points:points(diffuser.map(project)),fill:cool,opacity:n(s.all*.11)}));
    behind.push(haze(project([66,75,61]),s.scale*65,s.scale*31,s.all*.54));
  }
  behind.push('<g clip-path="url(#inner-volume)">'+mist.join('')+'</g>');

  for(const [i,{lens,hit,end}] of paths.entries()) {
    const arrive=[2.04,3.36,4.68][i];
    const incident=fade(t,arrive,arrive+.70);
    const reflect=fade(t,7.18+i*.64,7.90+i*.64);
    if(s.dryAlign>.003 && incident>.002) {
      const head=project(lerp(lens,hit,incident));
      over.push(line([project(lens),head],red,2.7,s.dryAlign*(.41+.24*incident)));
      over.push(dot(project(lens),4.7,red,s.dryAlign*.76));
      over.push(dot(head,incident<.99?5.6:4.4,red,s.dryAlign*.78));
    }
    if(s.dryAlign>.003 && reflect>.002) {
      const tail=project(lerp(hit,end,reflect));
      over.push(line([project(hit),tail],red,3.6,s.dryAlign*.87));
      if(reflect<.995) over.push(dot(tail,4,red,s.dryAlign*.87));
    }
    if(s.final>.003) {
      over.push(line([project(lens),project(hit),project(end)],red,2.5,s.final*.16));
      const z=55+95*s.all;
      for(const [a,b] of [[lens,hit],[hit,end]]) {
        if(z<=b[2]) continue;
        const visible=lerp(a,b,clamp((a[2]-z)/(a[2]-b[2])));
        const lit=[project(visible),project(b)];
        over.push(line(lit,'#dc6b7c',10,s.all*.12));
        over.push(line(lit,red,3.45,s.all*.87));
      }
    }
  }

  const tankNote=vis(12.48,12.94,15.58,16.38);
  if(tankNote>.003) {
    const anchor=project(atomizer);
    const displayY=Math.min(842,anchor[1]+35);
    const displayX=Math.min(1696,Math.max(anchor[0]+165,1520));
    over.push(line([anchor,[displayX-52,displayY],[displayX-14,displayY]],water,2.6,tankNote*.84));
    over.push(dot(anchor,4.5,water,tankNote));
    words('Mist transducer',displayX,displayY+9,'annotation',water,tankNote,'left');
  }
  words('Illustrative light paths',151,160,'annotation','#46535a',
    Math.max(vis(2.45,2.88,10.98,11.58),fade(t,18.02,18.50)),'left');
  subtitle('Three laser modules aim down at three mirrors.',vis(.46,.81,6.08,6.51));
  subtitle('Each mirror redirects its own beam.',vis(6.55,6.94,11.19,11.75));
  subtitle('Mist rises through the lid of the wet compartment.',vis(11.87,12.29,16.28,16.80));
  subtitle('The mist makes the red reflections visible.',fade(t,17.08,17.62));
  return {defs,behind:behind.join(''),over:over.join(''),text};
}

const indexes=process.argv.slice(3).map(Number);
const dir=path.join(here,output);
const frames=path.join(dir,'frames');
fs.mkdirSync(frames,{recursive:true});
const manifest=[];
const tailOnly=output==='v2-tail';
const first=tailOnly?432:0;
if(tailOnly) {
  const camera=scene(18.6);
  const fixed=[camera.x,435,3.39,camera.yaw,camera.pitch,...camera.target];
  const legs=paths.flatMap(({lens,hit,end})=>[lens.concat(hit),hit.concat(end)]);
  fs.writeFileSync(path.join(dir,'volume.txt'),[fixed.join(' '),...legs.map(leg=>leg.join(' '))].join('\n'));
}
for(const index of indexes.length ? indexes : Array.from({length:nframes-first},(_,i)=>i+first)) {
  const tail=tailOnly||(stable&&index>=432);
  const t=index/fps;
  const spec=scene(t);
  if(tail) {
    const close=fade(t,18,18.48);
    spec.scale=mix(spec.scale,3.39,close);
    spec.y=mix(spec.y,435,close);
  }
  const {art,project}=model(spec);
  const layer=composition(spec,project);
  const background=output==='alpha'||stable||tail?'':'<rect width="1920" height="1080" fill="'+paper+'"/>';
  const svg='<svg xmlns="http://www.w3.org/2000/svg" width="3840" height="2160" viewBox="0 0 1920 1080">'
    +layer.defs+background+(tail?'':layer.behind)+art
    +(tail?'':'<g clip-path="url(#art-frame)" stroke-linecap="round" stroke-linejoin="round">'+layer.over+'</g>')+'</svg>';
  const file='f-'+String(index).padStart(4,'0')+'.svg';
  fs.writeFileSync(path.join(frames,file),svg);
  manifest.push({index,file,text:layer.text});
}
fs.writeFileSync(path.join(dir,indexes.length?'keys.json':'timeline.json'),JSON.stringify(manifest));
console.log('Prepared '+manifest.length+' optics frames from '+parts.length+' original CAD groups.');
