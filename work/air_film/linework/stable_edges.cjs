const assert = require('node:assert/strict');

function edgePieces(a,b,tolerance,probeX=0) {
  const length=Math.hypot(a.x-b.x,a.y-b.y);
  if(length<.65) return [];
  const count=Math.max(1,Math.ceil(length/1.3));
  const at=u=>({x:a.x+(b.x-a.x)*u,y:a.y+(b.y-a.y)*u,z:a.z+(b.z-a.z)*u});
  const segments=[];
  let from=-1,previous=0;
  for(let i=0;i<=count;i++) {
    const p=at(i/count);
    // Blend depth coverage around the projected edge and interpolate where it
    // emerges, so a single raster sample cannot toggle a whole stroke.
    const x=clamp((p.x+probeX)*BUFFER_SCALE-.5,0,BW-1),y=clamp(p.y*BUFFER_SCALE-.5,0,BH-1);
    const ix=Math.min(Math.floor(x),BW-2),iy=Math.min(Math.floor(y),BH-2);
    const u=x-ix,v=y-iy,index=iy*BW+ix;
    const z=p.z+tolerance;
    const coverage=k=>clamp((z-depth[k]+.85)/1.7,0,1);
    const top=coverage(index)*(1-u)+coverage(index+1)*u;
    const bottom=coverage(index+BW)*(1-u)+coverage(index+BW+1)*u;
    const weight=top*(1-v)+bottom*v-.40;
    if(i===0 && weight>=0) from=0;
    if(i>0 && (previous>=0)!==(weight>=0)) {
      const crossing=(i-1+previous/(previous-weight))/count;
      if(weight>=0) from=crossing;
      else if(from>=0) {
        if((crossing-from)*length>.82) segments.push([at(from),at(crossing)]);
        from=-1;
      }
    }
    previous=weight;
  }
  if(from>=0 && (1-from)*length>.82) segments.push([at(from),b]);
  return segments;
}

module.exports = function withStableEdges(source) {
  const old=/function edgePieces\(a,b,tolerance(?:,probeX=0)?\) \{[\s\S]*?\n\}(?=\n\nfunction svgDash)/;
  assert(old.test(source),'Original depth edge routine changed');
  return source.replace(old,edgePieces.toString());
};
