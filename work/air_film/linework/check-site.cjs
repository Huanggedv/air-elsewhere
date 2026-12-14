const assert = require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const root=path.resolve(__dirname,'../../..');
const site=path.join(root,'sites/air-elsewhere-exploded/dist');
const markup=fs.readFileSync(path.join(site,'index.html'),'utf8');
const app=fs.readFileSync(path.join(site,'editor.js'),'utf8');
const model=fs.readFileSync(path.join(site,'model.js'),'utf8');
const nodes=new Map();

function fake(extra={}) {
  return {
    style:{setProperty(){}}, textContent:'', hidden:false,
    children:[], listeners:{}, attrs:{},
    setAttribute(key,value){this.attrs[key]=value;},
    addEventListener(name,listener){this.listeners[name]=listener;},
    append(child){this.children.push(child);},
    ...extra,
  };
}

function get(id) {
  if (!nodes.has(id)) nodes.set(id,fake());
  return nodes.get(id);
}

const attr=(match,key)=>match.match(new RegExp(key+'="([^"]+)"'))?.[1];
const inputs = key => [...markup.matchAll(new RegExp('<[^>]*data-'+key+'="([^"]+)"[^>]*>','g'))].map(([match,value])=>
  fake({dataset:{[key]:value},type:attr(match,'type'),min:attr(match,'min'),max:attr(match,'max')}));
const fields={global:inputs('global'),part:inputs('part'),view:inputs('view')};
const doc={
  querySelector(s){return get(s.replace('#',''));},
  querySelectorAll(s){return fields[s.match(/data-(global|part|view)/)[1]];},
  getElementById:get,
  createElement:fake,
};
const queue=[];
const stored={};
const ctx=vm.createContext({window:{},document:doc,localStorage:{setItem(k,v){stored[k]=v;},getItem(){return null;}},
  requestAnimationFrame:cb=>queue.push(cb), setTimeout:()=>0,clearTimeout(){}, console, performance, URL, Blob});
vm.runInContext(model,ctx);
vm.runInContext(app,ctx);
const run=()=>{const t=performance.now(); while(queue.length) queue.shift()(); return Math.round(performance.now()-t);};
const time=run();
const snapshot = get('drawing').innerHTML;
assert.equal(get('partPicker').children.length,31);
assert.equal((snapshot.match(/class="callout"/g)||[]).length,31);
assert.match(snapshot,/Mist transducer/);
assert.match(snapshot,/#ff7a4c/);
const offsets=vm.runInContext("JSON.stringify([pieceOffset(partById.get('tank')),pieceOffset(partById.get('mist'))])",ctx);
assert.deepEqual(...JSON.parse(offsets));
function exportSvg(contents,name){
  fs.writeFileSync(path.join(__dirname,name),`<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="900" viewBox="0 0 1160 900">${contents}</svg>`);
}
exportSvg(snapshot,'site-default.svg');
function control(key,value,section='global'){
  const node=fields[section].find(x=>x.dataset[section]===key);
  if (typeof value==='boolean') node.checked=value;
  else node.value=value;
  node.listeners.input();
  run();
}
control('cutaway',false);
assert.notEqual(get('drawing').innerHTML,snapshot);
assert.match(get('drawing').innerHTML,/Mist transducer/);
control('explode','0');
assert.equal(get('explodeRead').textContent,'0%');
control('background','#353148');
assert.match(get('drawing').innerHTML,/fill="#353148"/);
control('language','zh');
assert.match(get('drawing').innerHTML,/雾化头/);
control('style','dot');
assert.match(get('drawing').innerHTML,/stroke-dasharray=/);
control('labels',false);
assert.doesNotMatch(get('drawing').innerHTML,/class="callout"/);
get('partTab').listeners.click();
run();
assert.equal(get('globalPanel').hidden,true);
get('partPicker').value='mist';
get('partPicker').listeners.change();
run();
assert.equal(get('partPlacement').disabled,true);
get('partPicker').value='led';
get('partPicker').listeners.change();
run();
control('visible',false,'part');
assert.equal(JSON.parse(Object.values(stored)[0]).parts.led.visible,false);
get('resetPart').listeners.click();
run();
assert.equal(JSON.parse(Object.values(stored)[0]).parts.led,undefined);
get('resetAll').listeners.click();
run();
assert.equal(get('explodeRead').textContent,'100%');
for (const button of fields.view) {button.listeners.click();run();assert.equal(button.attrs['aria-pressed'],'true');}
console.log('Checked defaults, 31 labels, reservoir cutaway, linked transducer, sliders, view presets, part overrides, reset and persistence. Initial frame: '+time+' ms.');
