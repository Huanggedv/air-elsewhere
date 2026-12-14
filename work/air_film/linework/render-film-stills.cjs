const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const root = path.resolve(__dirname, '../../..');
const site = path.join(root, 'sites/air-elsewhere-exploded/dist');
const markup = fs.readFileSync(path.join(site, 'index.html'), 'utf8');
const app = fs.readFileSync(path.join(site, 'editor.js'), 'utf8')
  .replace('const DW = 1160;', 'const DW = 1500;')
  .replace('const BW = 580;', 'const BW = 750;')
  .replace('(g.labels?664:950)', '(g.labels?795:1150)')
  .replace('778/Math.max(1,hiY-loY)', '745/Math.max(1,hiY-loY)')
  .replace('return placement.offset.map', 'return (shotOffsets[placement.id] || placement.offset).map')
  .replace('const projected=[];', `const projected=[];
        const spread = exactPitch===90 && part.id==='corners' && g.explode>0;
        const cornerX = spread ? Math.sign(verts[0]-100)*23*g.explode : 0;
        const cornerY = spread ? Math.sign(verts[1]-80)*23*g.explode : 0;`)
  .replace('verts[j]+shift[0],verts[j+1]+shift[1],verts[j+2]+shift[2]', 'verts[j]+shift[0]+cornerX,verts[j+1]+shift[1]+cornerY,verts[j+2]+shift[2]')
  .replace('g.labels ? callouts(items)', 'g.labels ? callouts(items,originX+loX*scale,originX+hiX*scale)')
  .replace('function callouts(items)', 'function callouts(items,inkLeft,inkRight)')
  .replace('sides[item.part.side].push', "sides[(exactPitch===90 && ({feather:'left',breadboard:'left',floorLeft:'right'}[item.part.id])) || item.part.side].push")
  .replace('const textX=left?20:DW-20;', 'const textX=left?inkLeft-70:inkRight+70;')
  .replace('const endX=left?textX+columns+12:textX-columns-12;', 'const endX=left?textX+10:textX-10;')
  .replace('(endX*.42+anchor.x*.58)', '(endX*.62+anchor.x*.38)')
  .replace("${left?'start':'end'}", "${left?'end':'start'}");
const model = fs.readFileSync(path.join(site, 'model.js'), 'utf8');
const nodes = new Map();

function node(extra = {}) {
  return {
    style: { setProperty() {} }, children: [],
    setAttribute() {}, addEventListener() {},
    append(child) { this.children.push(child); },
    ...extra,
  };
}

function get(id) {
  if (!nodes.has(id)) nodes.set(id, node());
  return nodes.get(id);
}

const document = {
  querySelector(s) { return get(s.replace('#', '')); },
  querySelectorAll() { return []; },
  getElementById: get,
  createElement: node,
};
assert.match(markup, /id="drawing"/);
const ctx = vm.createContext({
  window: {}, document, localStorage: { getItem() { return null; } },
  requestAnimationFrame() {}, console,
});
vm.runInContext(model, ctx);
vm.runInContext(app, ctx);

const preset = JSON.parse(fs.readFileSync(path.join(root, 'outputs/Air_Elsewhere_Film/Air Elsewhere - 动画分镜与图面预设.json'), 'utf8'));
const topCenters = {
  roof:[100,110], corners:[187,43],
  glazingFront:[100,5], glazingBack:[100,217], glazingLeft:[-29,111], glazingRight:[229,111],
  laser1:[15,271], laser2:[89,271], laser3:[161,271],
  servoFrame:[27,328], servo:[89,328], horn:[144,328],
  fork:[-43,302], shaft:[-43,215], bearing:[-43,257],
  bridge:[-128,315], mirror1:[-120,170], mirror2:[-120,216], mirror3:[-120,262],
  diffuser:[-128,71], feather:[-119,-20], led:[-119,-87], breadboard:[-119,-153],
  tank:[330,165], tankLid:[300,252], platform:[390,156],
  baseLeft:[29,-91], baseRight:[145,-91], floorLeft:[263,-91], floorRight:[386,-91],
};
const parts = ctx.window.AIR_PARTS;
const topOffsets = Object.fromEntries(Object.entries(topCenters).map(([id,[x,y]]) => {
  const {anchor,offset} = parts.find(part => part.id===id);
  return [id,[x-anchor[0],y-anchor[1],offset[2]]];
}));
fs.writeFileSync(path.join(__dirname,'film-top-offsets.json'),JSON.stringify(topOffsets,null,2)+'\n');
for (const [name, yaw, pitch] of [
  ['axonometric', preset.global.yaw, preset.global.pitch],
  ['front',0,0], ['side',90,0], ['top',0,90],
]) {
  ctx.inputs = {...preset, global:{...preset.global,yaw,pitch,explode:1}};
  ctx.exactPitch = pitch;
  ctx.shotOffsets = name==='top' ? topOffsets : {};
  vm.runInContext('state=sanitize(inputs);state.global.pitch=exactPitch;paint()',ctx);
  const content = get('drawing').innerHTML;
  assert.equal((content.match(/class="callout"/g)||[]).length,31);
  fs.writeFileSync(path.join(__dirname,'film-'+name+'.svg'),
    `<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="900" viewBox="0 0 1500 900">${content}</svg>`);
}
