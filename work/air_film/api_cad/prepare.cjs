const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const withStableEdges = require('../linework/stable_edges.cjs');

const here = __dirname;
const root = path.resolve(here, '../../..');
const project = path.join(root, 'sites/air-elsewhere-exploded/dist');
const data = JSON.parse(fs.readFileSync(path.join(root, 'outputs/V6_展演控制台/dist/recording.json')));
const coast = JSON.parse(fs.readFileSync(path.join(here, 'bay-shoreline.json')));
const renderDir = process.env.AIR_CAD_RENDER_DIR || path.join(here, 'v2');
const stable = process.env.AIR_CAD_STABLE === '1';
const destination = path.join(renderDir, 'frames');
fs.mkdirSync(destination, {recursive: true});

const fps = 24;
const seconds = 23.5;
const total = fps * seconds;
const mirrorIds = ['mirror1', 'mirror2', 'mirror3'];
const driveIds = ['servo', 'servoFrame', 'horn', 'fork', 'shaft', 'bridge', 'bearing', ...mirrorIds];
const rotatingIds = ['horn', 'fork', 'shaft', ...mirrorIds];
const ledIds = ['led', 'diffuser'];
const ink = '#242a2e', muted = '#4c5660';
const blue = '#284fb4', orange = '#bd4d20', aqua = '#196771', paper = '#fbfbfa';

function adapt(source, original, replacement) {
  assert(source.includes(original), `Original drawing renderer changed: ${original}`);
  return source.replace(original, replacement);
}

let source = fs.readFileSync(path.join(project, 'editor.js'), 'utf8');
for (const [original, updated] of [
  ['const DW = 1160;', 'const DW = 1920;'],
  ['const DH = 900;', 'const DH = 1080;'],
  ['const BW = 580;', stable ? 'const BW = 1920;' : 'const BW = 960;'],
  ['const BH = 450;', stable ? 'const BH = 1080;' : 'const BH = 540;'],
  ['const depth = new Float32Array(BW * BH);',
   'const sceneDepth = new Float32Array(BW*BH), focusDepth = new Float32Array(BW*BH); let depth=sceneDepth;'],
  ['function edgePieces(a,b,tolerance) {', 'function edgePieces(a,b,tolerance,probeX=0) {'],
  ['Math.floor(p.x*BUFFER_SCALE)', 'Math.floor((p.x+probeX)*BUFFER_SCALE)'],
  ["return placement.offset.map((value,i) => value*amount+cfg['xyz'[i]]);",
   "return placement.offset.map((value,i) => value*amount+cfg['xyz'[i]]+(shot.offsets[placement.id]?.[i]||0));"],
  ['for (const [side,[verts,faces,normals,edges]] of forms) {',
   'for (const [index,[side,[verts,faces,normals,edges]]] of forms.entries()) {'],
  ['const projected=[];', `const projected=[];
        const rotor=rotatingIds.includes(part.id);
        const c=Math.cos(shot.turn), s=Math.sin(shot.turn);
        const split=part.id==='mirror2' ? [-7,14,-24,-43][index]*shot.split : 0;
        const transformed = rotor && shot.turn!==0
          ? normals.map((value,i) => i%3===0 ? value*c-normals[i+1]*s : i%3===1 ? normals[i-1]*s+value*c : value)
          : normals;`],
  ['projected.push(locate(point([verts[j]+shift[0],verts[j+1]+shift[1],verts[j+2]+shift[2]],view)));',
   `const x=verts[j]-60, y=verts[j+1]-80+split, z=verts[j+2];
          projected.push(locate(point([
            60+shift[0]+(rotor ? c*x-s*y : x),
            80+shift[1]+(rotor ? s*x+c*y : y),
            z+shift[2],
          ],view)));`],
  ['item.shapes.push({projected,faces,normals,edges,ghost:', 'item.shapes.push({projected,verts,faces,normals:transformed,edges,ghost:'],
  ['const scale = g.zoom*Math.min((g.labels?664:950)/Math.max(1,hiX-loX),778/Math.max(1,hiY-loY));',
   'const scale = shot.zoom*Math.min(708/Math.max(1,hiX-loX),762/Math.max(1,hiY-loY));'],
  ['const originX=DW/2-(hiX+loX)*scale/2;', 'const originX=shot.centerX-(hiX+loX)*scale/2;'],
  ['const originY=DH/2-(hiY+loY)*scale/2;', 'const originY=shot.centerY-(hiY+loY)*scale/2;'],
  ['depth.fill(-1e7);', 'depth=sceneDepth; depth.fill(-1e7);'],
  ['const drawingParts = [];', `if(shot.focus.length){
    depth=focusDepth; depth.fill(-1e7);
    for (const item of items) if (shot.focus.includes(item.part.id)) {
      for (const {projected,faces,ghost} of item.shapes) {
        if(ghost) continue;
        for(let j=0;j<faces.length;j+=3) raster(projected[faces[j]],projected[faces[j+1]],projected[faces[j+2]]);
      }
    }
  }
  const drawingParts = [];
  const activeParts = [];
  const litFaces = [];`],
  ['const color=strokeFor(part,cfg);', `const active=shot.focus.includes(part.id);
    depth=active && shot.focus.length ? focusDepth : sceneDepth;
    const color=strokeFor(part,cfg);`],
  ['for (const {projected,normals,edges,ghost} of shapes) {', `for (const [meshIndex,{projected,verts,normals,edges,ghost}] of shapes.entries()) {
      const ledCap=part.id==='led' && meshIndex>0;
      const glass=part.id.startsWith('mirror') && meshIndex===3;
      if(active && (ledCap || glass)) {
        const axis=ledCap ? 2 : 1;
        const values=verts.filter((_,index)=>index%3===axis);
        const plane=ledCap ? Math.max(...values) : Math.min(...values);
        const surface=projected.filter((_,index)=>Math.abs(verts[index*3+axis]-plane)<.002);
        const middle=surface.reduce((sum,p)=>({x:sum.x+p.x/surface.length,y:sum.y+p.y/surface.length}),{x:0,y:0});
        surface.sort((a,b)=>Math.atan2(a.y-middle.y,a.x-middle.x)-Math.atan2(b.y-middle.y,b.x-middle.x));
        const points=surface.map(p=>p.x.toFixed(1)+','+p.y.toFixed(1)).join(' ');
        litFaces.push('<polygon points="'+points+'" fill="'+color+'" opacity="'+(ledCap ? .48 : .12*shot.focusLevel)+'"/>');
      }`],
  ['drawingParts.push(path(detail,color,width*.82,kind,.79),path(solid,color,width*1.25,kind));',
   '(active ? activeParts : drawingParts).push(path(detail,color,width*.82,kind,.79),path(solid,color,width*1.25,kind));'],
  ['(ghost?soft:outline?solid:detail).push(...edgePieces(a,b,ghost?tol*.65:tol));', `let probeX=0;
        if(part.id==='bearing' && outline && !ghost) {
          const first=3*edges[j], last=3*edges[j+1];
          const extent=meshIndex===0 ? [64,71,10] : [71,87,8];
          if(Math.min(verts[first+2],verts[last+2])===extent[0] &&
             Math.max(verts[first+2],verts[last+2])===extent[1] &&
             Math.abs(verts[first]-verts[last])<.002 && Math.abs(verts[first+1]-verts[last+1])<.002 &&
             Math.abs(Math.hypot(verts[first]-60,verts[first+1]-80)-extent[2])<.002) {
            // A depth pixel centered just inside a curved rim can wrongly hide its own tangent.
            // Probe outboard while retaining the original edge coordinates and foreground checks.
            probeX=2.1*Math.sign(a.x-item.anchor.x);
          }
        }
        (ghost?soft:outline?solid:detail).push(...edgePieces(a,b,ghost?tol*.65:tol,probeX));`],
]) {
  source = adapt(source, original, updated);
}
source = adapt(source,
  "${drawingParts.join('')}</g>`+labels;",
  "${drawingParts.join('')}${litFaces.join('')}${activeParts.join('')}</g>`+labels;\n  anchors=Object.fromEntries(items.map(item=>[item.part.id,nearestInk(item)]));");
source = adapt(source, 'background+`<g fill="none"', 'background+`<g clip-path="url(#model-frame)" fill="none"');
if (stable) source = withStableEdges(source);

function element() {
  return {style: {setProperty(){}}, addEventListener(){}, setAttribute(){}, append(){}};
}
const nodes = new Map();
const get = id => {
  if (!nodes.has(id)) nodes.set(id, element());
  return nodes.get(id);
};
const document = {
  querySelector: s => get(s.slice(1)), querySelectorAll: () => [],
  getElementById: get, createElement: element,
};
const ctx = vm.createContext({
  window: {}, document, console, localStorage: {}, requestAnimationFrame(){},
  rotatingIds, anchors: null,
});
vm.runInContext(fs.readFileSync(path.join(project, 'model.js'), 'utf8'), ctx);
vm.runInContext(source, ctx);
const parts = ctx.window.AIR_PARTS;
assert.equal(parts.length, 31);
assert(mirrorIds.every(id => parts.find(part => part.id === id).geometry.length === 4));

const clip = t => Math.min(1, Math.max(0, t));
const tween = (t, from, to) => clip((t-from)/(to-from));
const ease = t => t*t*(3-2*t);
const fade = (t, from, to) => ease(tween(t, from, to));
const mix = (a,b,t) => a+(b-a)*t;
function color(a, b, t) {
  const point = (c, i) => parseInt(c.slice(i, i+2), 16);
  return '#' + [1,3,5].map(i => Math.round(mix(point(a,i),point(b,i),t)).toString(16).padStart(2,'0')).join('');
}

const [windMin, windMax] = [Math.min,Math.max].map(fn => fn(...data.samples.map(x=>x[1])));
const [airMin, airMax] = [Math.min,Math.max].map(fn => fn(...data.samples.map(x=>x[0])));
const lightSamples = data.samples.slice(52,72).map(pair=>pair[0]);
const lowWind = data.samples[79][1];
const highWind = data.samples[45][1];
const period = wind => Math.max(12, (34-27.5*clip((wind-windMin)/(windMax-windMin)))/1.5);
const poses = [];
let phase = 0;
for (let frame=0;frame<total;frame++) {
  const t = frame/fps;
  const speed = mix(lowWind,highWind,fade(t,17.48,17.94));
  const motion = fade(t,14.05,14.34)*(1-fade(t,20.61,21.16));
  if(t>14.05) phase+=(2*Math.PI*7/period(speed))/fps;
  poses.push(motion*Math.sin(phase)*Math.PI/9);
}

function spec(i) {
  const t=i/fps;
  const settled=fade(t,20.43,22.18);
  const board=fade(t,6.27,6.54)*(1-fade(t,7.48,8.02));
  const light=fade(t,7.78,8.45)*(1-fade(t,11.80,12.25));
  const drive=fade(t,11.87,12.54)*(1-settled);
  const focus=[...(board>.002 ? ['feather'] : []), ...(light>.002 ? ledIds : []), ...(drive>.002 ? driveIds : [])];
  const focusLevel=Math.max(board*.64,light,drive);
  const sampleIndex=Math.floor(tween(t,8.91,11.14)*(lightSamples.length-1));
  const sample=lightSamples[sampleIndex];
  const heat=ease(clip((sample-airMin)/(airMax-airMin)));
  const tint=color(blue,orange,heat);
  const split=fade(t,12.02,12.80)*(1-fade(t,13.30,14.07));
  const lift=fade(t,4.20,5.47)*(1-fade(t,7.78,8.18));
  const offsets={
    feather:[-14*lift,-10*lift,8*lift], breadboard:[-14*lift,-10*lift,4*lift],
    led:[-15*light,-23*light,8*light], diffuser:[0,0,12*light],
    mirror1:[0,12*split,-15*split], mirror3:[0,16*split,15*split],
  };
  const approach=fade(t,.37,3.20);
  const ledCamera=fade(t,7.45,8.68)*(1-fade(t,11.77,13.19));
  const mirrorCamera=fade(t,11.73,13.20)*(1-settled);
  const yaw=mix(-39,-30,approach)-5*ledCamera-16*mirrorCamera;
  const pitch=16+11*ledCamera-6*mirrorCamera;
  const centerX=mix(1160,1295,approach)-54*ledCamera-105*mirrorCamera-335*settled;
  const centerY=485-33*ledCamera-92*mirrorCamera;
  const zoom=.92+.09*approach+.23*ledCamera+.37*mirrorCamera;
  return {i,t,focus,focusLevel,board,light,drive,sample,sampleIndex,tint,split,yaw,pitch,centerX,centerY,zoom,offsets,turn:poses[i],settled};
}

function paint(shot) {
  const controls=Object.fromEntries(parts.map(part=>{
    const active=shot.focus.includes(part.id);
    const matte=color('#29343b','#7b878e',shot.focusLevel);
    const weight=part.id==='feather' ? shot.board : ledIds.includes(part.id) ? shot.light : shot.drive;
    let accent=matte;
    if(active) {
      const hue=part.id==='feather' ? blue : ledIds.includes(part.id) ? shot.tint : aqua;
      accent=color(matte,hue,weight);
    } else if(shot.focusLevel===0 && part.id.startsWith('laser')) accent='#7b6794';
    return [part.id,{color:accent,width:active ? 1+.44*weight : 1}];
  }));
  ctx.shot=shot;
  ctx.settings={global:{
    background:paper,line:ink,width:1.83,explode:0,yaw:shot.yaw,pitch:shot.pitch,
    labels:false,accents:false,guides:false,cutaway:shot.focusLevel>.16,
  },parts:controls};
  vm.runInContext('state=sanitize(settings);paint()',ctx);
  return {geometry:get('drawing').innerHTML,anchors:ctx.anchors};
}

const num=n=>Number(n).toFixed(2);
const point=(x,y)=>({x,y});
const circle=(p,r,fill,opacity=1)=>`<circle cx="${num(p.x)}" cy="${num(p.y)}" r="${r}" fill="${fill}" opacity="${opacity}"/>`;
const poly=(points,stroke=ink,width=1.2,opacity=1,dash='')=>
  `<polyline points="${points.map(p=>`${num(p.x)},${num(p.y)}`).join(' ')}" fill="none" stroke="${stroke}" stroke-width="${width}" opacity="${opacity}" ${dash?`stroke-dasharray="${dash}"`:''}/>`;
const geo=(lon,lat)=>point(158+(lon+122.58)/.41*555,221+(38.015-lat)/.285*487);
const geoRings=coast.map(group=>group.map(ring=>ring.map(([lon,lat],i)=>{
  const p=geo(lon,lat);
  return `${i===0?'M':'L'}${num(p.x)},${num(p.y)}`;
}).join('')+'Z').join(''));
const pin=geo(-122.2727,37.8716);

function segmentOf(points,start,end) {
  const lengths=points.slice(1).map((p,i)=>Math.hypot(p.x-points[i].x,p.y-points[i].y));
  const full=lengths.reduce((sum,length)=>sum+length,0);
  let traveled=0;
  const segment=[];
  for(const [i,length] of lengths.entries()) {
    const left=Math.max(0,start*full-traveled);
    const right=Math.min(length,end*full-traveled);
    if(length>0 && right>left) {
      for(const position of [left,right]) {
        const ratio=position/length;
        segment.push(point(mix(points[i].x,points[i+1].x,ratio),mix(points[i].y,points[i+1].y,ratio)));
      }
    }
    traveled+=length;
  }
  return segment;
}

function overlay(shot, a) {
  const text=[];
  const vectors=[];
  const t=shot.t;
  function words(value,x,y,size=34,fill=ink,alignment='left',opacity=1) {
    if(opacity>.001)text.push({value,x,y,size,fill,alignment,opacity});
  }
  function visible(inFrom,inTo,outFrom,outTo) {
    return fade(t,inFrom,inTo)*(1-fade(t,outFrom,outTo));
  }
  function caption(value,opacity) {
    words(value,960,984,43,ink,'center',opacity);
  }
  function pulse(points,from,to,hue,alpha) {
    if(t<from || t>=to) return;
    const progress=tween(t,from,to);
    const tail=segmentOf(points,Math.max(0,progress-.20),progress);
    if(!tail.length) return;
    vectors.push(poly(tail,hue,5.8,alpha),circle(tail.at(-1),8.1,hue,alpha));
  }

  if(t<3.6) {
    const slide=fade(t,2.02,3.39);
    const scale=mix(1,.30,slide);
    const dx=(160-pin.x*scale)*slide;
    const dy=(465-pin.y*scale)*slide;
    const map=visible(.13,.57,2.34,3.20);
    const mapPin=point(pin.x*scale+dx,pin.y*scale+dy);
    vectors.push(`<g opacity="${map}" transform="translate(${num(dx)} ${num(dy)}) scale(${num(scale)})">`);
    vectors.push('<rect x="158" y="221" width="555" height="487" fill="#d6e2e9"/>');
    for(const p of geoRings) vectors.push(`<path d="${p}" fill="${paper}" fill-rule="evenodd" stroke="#8095a2" stroke-width="1.9"/>`);
    vectors.push('</g>');
    vectors.push(circle(mapPin,mix(16,10,slide),'#ffffff',visible(.18,.52,3.18,3.52)),
      circle(mapPin,mix(10,7,slide),blue,visible(.18,.52,3.48,3.60)));
    words('San Francisco Bay',350,562,26,'#425764','center',map*(1-slide));
    words('Berkeley, California',158-32*slide,769-52*slide,42,ink,'left',visible(.36,.74,2.10,2.81));
  }
  caption('This display responds to Berkeley’s air quality and wind speed.',visible(.47,.84,2.95,3.32));

  const flow=visible(3.04,3.63,7.28,8.04);
  if(flow>.001) {
    const start=point(160,465);
    const mac=point(542,465);
    const usb=point(790,504);
    const inputs=[
      [start,point(228,404),point(461,404),mac],
      [start,point(228,526),point(461,526),mac],
    ];
    const route=[mac,point(740,465),usb,point(885,599),a.feather];
    const macOn=fade(t,4.84,5.14);
    const usbOn=fade(t,5.46,5.79);
    const boardOn=fade(t,6.27,6.54);
    vectors.push(poly(inputs[0],blue,2.7,flow*.65),poly(inputs[1],aqua,2.7,flow*.65),
      poly(route,'#516373',3.2,flow*.77));
    if(t>=5.13) {
      const traveled=segmentOf(route,0,tween(t,5.13,6.43));
      if(traveled.length) vectors.push(poly(traveled,blue,4.05,flow*.82));
    }
    vectors.push(circle(start,7,blue,flow),circle(mac,6.5,color('#84919c',blue,macOn),flow),
      circle(usb,6,color('#84919c',blue,usbOn),flow));
    pulse(inputs[0],3.72,4.81,blue,flow);
    pulse(inputs[1],3.95,5.06,aqua,flow);
    pulse(route,5.13,6.43,blue,flow);
    if(t>=6.37) {
      const ping=tween(t,6.37,6.91);
      const halo=9+31*ping;
      vectors.push(`<circle cx="${num(a.feather.x)}" cy="${num(a.feather.y)}" r="${num(halo)}" fill="none" stroke="${blue}" stroke-width="3" opacity="${num((1-ping)*flow*.84)}"/>`);
      vectors.push(circle(a.feather,7,blue,flow*boardOn));
    }
    words('Open-Meteo',156,316,47,ink,'left',flow);
    words('PM2.5',240,382,32,blue,'left',flow*(1-.45*macOn));
    words('10 m wind',240,569,32,aqua,'left',flow*(1-.45*macOn));
    words('Mac browser',545,427,35,ink,'left',flow*macOn);
    words('USB serial',804,503,30,ink,'left',flow*usbOn);
    if(boardOn>.001) {
      const labelY=a.feather.y+41;
      vectors.push(poly([point(873,labelY),point(925,labelY),a.feather],blue,2.2,flow*boardOn*.73));
      words('Feather ESP32',858,labelY+9,31,blue,'right',flow*boardOn);
    }
  }
  caption('The Mac console sends both readings to the Feather over USB.',visible(3.51,3.92,7.43,7.90));

  const air=visible(8.10,8.51,11.49,12.05);
  if(air>.001) {
    words('PM2.5',160,356,41,ink,'left',air);
    words(shot.sample.toFixed(1),160,449,73,shot.tint,'left',air);
    words('µg/m³',319,449,32,muted,'left',air);
    const x=161,y=520,w=427,h=110;
    const samples=lightSamples.map((v,i)=>point(x+i*w/(lightSamples.length-1),y+h*(1-v/40)));
    const stop=shot.sampleIndex;
    vectors.push(poly([point(x,y+h),point(x+w,y+h)],'#88959e',2,air*.66),
      poly(samples,'#88959e',2.5,air*.57),
      poly(samples.slice(0,stop+1),shot.tint,4.2,air),circle(samples[stop],6.5,shot.tint,air));
    const labelY=a.led.y-40;
    vectors.push(poly([point(622,labelY),point(741,labelY),a.led],shot.tint,2.8,air*.79),
      circle(a.led,5.2,shot.tint,air));
    words('LED matrix',610,labelY+9,31,shot.tint,'right',air);
  }
  caption('Higher PM2.5 shifts the light from blue to orange.',visible(8.00,8.43,11.63,12.06));

  const wind=visible(13.88,14.30,20.37,21.00);
  if(wind>.001) {
    const high=t>=17.71;
    const switchOpacity=1-.6*visible(17.49,17.71,17.71,17.99);
    words('10 m wind',160,552,37,ink,'left',wind);
    words((high ? highWind : lowWind).toFixed(1),160,635,65,aqua,'left',wind*switchOpacity);
    words('km/h',300,634,31,muted,'left',wind*switchOpacity);
  }
  const label=visible(12.67,12.98,13.64,14.13);
  if(label>.001) {
    const y=a.mirror2.y-24;
    vectors.push(poly([point(471,y),point(654,y),a.mirror2],aqua,2.4,label*.85),circle(a.mirror2,5,aqua,label));
    words('Mirror tray & clamps',456,y+9,32,aqua,'right',label);
  }
  caption('Stronger winds make the mirrors swing faster.',visible(12.35,12.75,20.65,21.24));
  words('Open-Meteo / Copernicus CAMS · Shoreline by the U.S. Census Bureau',960,984,29,muted,'center',fade(t,21.55,22.11));
  return {text,vectors:`<g stroke-linecap="round" stroke-linejoin="round">${vectors.join('')}</g>`};
}

const indices = process.argv.slice(2).map(Number);
const manifest = [];
for(const i of indices.length ? indices : Array.from({length:total},(_,i)=>i)){
  const shot=spec(i);
  const {geometry,anchors}=paint(shot);
  const gfx=overlay(shot,anchors);
  const file=`f-${String(i).padStart(4,'0')}.svg`;
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="3840" height="2160" viewBox="0 0 1920 1080"><defs><clipPath id="model-frame"><rect width="1920" height="925"/></clipPath></defs>${geometry}${gfx.vectors}</svg>`;
  fs.writeFileSync(path.join(destination,file),svg);
  manifest.push({index:i,file,text:gfx.text});
}
fs.writeFileSync(path.join(renderDir, indices.length?'keyframes.json':'timeline.json'),JSON.stringify(manifest));
console.log(`Rendered ${manifest.length} frames from the original ${parts.length}-component model.`);
