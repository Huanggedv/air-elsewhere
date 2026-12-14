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

const saved=JSON.parse(fs.readFileSync(path.join(root,'outputs/Air_Elsewhere_Film/Air Elsewhere - 动画分镜与图面预设.json'),'utf8'));

ctx.inputs=saved;
vm.runInContext('state=sanitize(inputs);paint()',ctx);
fs.writeFileSync(path.join(__dirname,'left-preferred.svg'),`<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="900" viewBox="0 0 1160 900">${get('drawing').innerHTML}</svg>`);
