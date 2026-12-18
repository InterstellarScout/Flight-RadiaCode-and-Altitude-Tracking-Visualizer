// Offline state polygons. The build includes the source and license in every page.
/* MAP_LICENSE */
const stateShapes=STATE_DATA;
function routeMap(canvas,repaint){
 const controls=document.getElementById('mapTools');
 let enabled=false,track,zoom=1,dx=0,dy=0,drag=null,gesture=0,pending=false;
 function schedule(){
  if(pending)return;
  pending=true;requestAnimationFrame(()=>{pending=false;repaint()})
 }
 function fit(){zoom=1;dx=dy=0;drag=null;gesture=0}
 function scale(factor,x=canvas.clientWidth/2,y=canvas.clientHeight/2){
  const next=Math.max(.125,Math.min(128,zoom*factor)),k=next/zoom;
  dx=dx*k+(x-canvas.clientWidth/2)*(1-k);
  dy=dy*k+(y-canvas.clientHeight/2)*(1-k);
  zoom=next;schedule()
 }
 function anchor(e,factor){
  const box=canvas.getBoundingClientRect();
  scale(factor,Number.isFinite(e.clientX)?e.clientX-box.left:undefined,Number.isFinite(e.clientY)?e.clientY-box.top:undefined)
 }
 canvas.addEventListener('wheel',e=>{
  if(!enabled||!e.deltaY)return;
  e.preventDefault();if(gesture)return;
  const pixels=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?canvas.clientHeight:1);
  anchor(e,Math.exp(-Math.max(-200,Math.min(200,pixels))*(e.ctrlKey?.012:.004)))
 },{passive:false});
 for(const type of ['gesturestart','gesturechange','gestureend']){
  canvas.addEventListener(type,e=>{
   if(!enabled)return;e.preventDefault();
   if(type==='gesturechange'&&gesture&&e.scale>0)anchor(e,e.scale/gesture);
   gesture=type==='gestureend'?0:e.scale||1
  },{passive:false})
 }
 canvas.addEventListener('pointerdown',e=>{
  if(!enabled||e.button!==0)return;
  canvas.setPointerCapture(e.pointerId);drag=[e.clientX-dx,e.clientY-dy];canvas.style.cursor='grabbing'
 });
 canvas.addEventListener('pointermove',e=>{
  if(!drag||!enabled)return;dx=e.clientX-drag[0];dy=e.clientY-drag[1];schedule()
 });
 canvas.addEventListener('lostpointercapture',()=>{drag=null;canvas.style.cursor=enabled?'grab':''});
 document.getElementById('zoomIn').onclick=()=>scale(1.5);
 document.getElementById('zoomOut').onclick=()=>scale(1/1.5);
 document.getElementById('fitRoute').onclick=()=>{fit();schedule()};
 function show(on){
  enabled=on;controls.hidden=!on;canvas.style.cursor=on?(drag?'grabbing':'grab'):'';
  if(!on){drag=null;gesture=0}
 }
 function paint(g,w,h,path,route,light=false){
  show(true);if(track!==path){track=path;fit()}
  const lons=path.map(p=>p[0]),lats=path.map(p=>p[1]);
  const west=Math.min(...lons),east=Math.max(...lons),north=Math.max(...lats),south=Math.min(...lats);
  const lon=(west+east)/2,lat=(north+south)/2,cos=Math.max(.01,Math.cos(lat*Math.PI/180));
  const size=zoom*Math.min(Math.max(1,w-88)/Math.max(.01,(east-west)*cos),Math.max(1,h-66)/Math.max(.01,north-south));
  const xy=p=>[w/2+dx+(p[0]-lon)*size*cos,h/2+dy+(lat-p[1])*size];
  g.save();g.fillStyle=light?'#d7ecf6':'#0b1c2b';g.fillRect(0,0,w,h);
  g.lineJoin='round';g.lineWidth=1;g.strokeStyle=light?'#9cb5bc':'#486372';
  const labels=[];
  for(const [id,polygons,center] of stateShapes){
   g.fillStyle=light?'#f2f5ee':'#1e3541';
   for(const rings of polygons){
    g.beginPath();
    for(const ring of rings){
     ring.forEach((p,i)=>{const [x,y]=xy(p);if(i)g.lineTo(x,y);else g.moveTo(x,y)});g.closePath()
    }
    g.fill('evenodd');g.stroke()
   }
   labels.push([id,...xy(center)])
  }
  const ends=[xy(path[0]),xy(path.at(-1))],used=[...ends];
  g.font='600 11px system-ui';g.textAlign='center';g.fillStyle=light?'#5e727a':'#91acb9';
  for(const [id,x,y] of labels){
   if(x<14||x>w-14||y<14||y>h-12||used.some(([a,b])=>Math.abs(a-x)<36&&Math.abs(b-y)<26))continue;
   g.fillText(id,x,y);used.push([x,y])
  }
  g.restore();
  function endpoints(){
   g.save();g.font='bold 13px system-ui';g.textAlign='center';
   ends.forEach(([x,y],i)=>{
    if(x<0||x>w||y<0||y>h)return;
    const name=route.split(' → ')[i]||['Start','End'][i],width=g.measureText(name).width+12;
    const cx=Math.max(width/2,Math.min(w-width/2,x)),cy=y<33?y+19:y-16;
    g.fillStyle='#0a1826';g.fillRect(cx-width/2,cy-11,width,21);
    g.fillStyle='#fff';g.fillText(name,cx,cy+4);
    g.beginPath();g.arc(x,y,4,0,2*Math.PI);g.fill();g.strokeStyle='#102132';g.lineWidth=1.5;g.stroke()
   });g.restore()
  }
  return {xy,endpoints}
 }
 return {paint,show}
}
