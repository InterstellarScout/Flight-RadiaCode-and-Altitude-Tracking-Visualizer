// Only the loopback launcher replaces this literal. Static HTML stays portable.
const localOutliers=null/* local outlier settings */;
const marksKey='flight-outliers-v1';
const channelNames={4:'dose',9:'dose',doseRate:'dose',5:'count',10:'count',countRate:'count',7:'total',13:'temp',temp:'temp'};
const outlierViews=new Set();
let hideMarks=true,marks=new Set(),writing=Promise.resolve();
function applyMarks(state){
 if(state?.version!==1||typeof state.hide!=='boolean'||!Array.isArray(state.marks)||
    !state.marks.every(key=>typeof key==='string'&&/^[0-9a-f]{24}:(dose|count|temp|total)$/.test(key)))throw Error('Invalid settings');
 hideMarks=state.hide;marks=new Set(state.marks)
}
try{applyMarks(localOutliers?.state||JSON.parse(localStorage.getItem(marksKey)))}catch{}
const snapshotMarks=()=>JSON.stringify({version:1,hide:hideMarks,marks:[...marks]});
function marksStatus(text){
 for(const el of document.querySelectorAll('.marks-status'))el.textContent=text
}
function persistMarks(){
 const body=snapshotMarks();
 if(localOutliers){
  marksStatus('Saving…');
  writing=writing.then(async()=>{
   const response=await fetch('/outliers',{method:'POST',headers:{'Content-Type':'application/json','X-Viewer-Token':localOutliers.token},body,keepalive:body.length<60000});
   if(!response.ok)throw Error('Save failed');
   marksStatus('Saved locally')
  }).catch(()=>marksStatus('Save failed. Download a copy below.'));
 }else{
  try{localStorage.setItem(marksKey,body);marksStatus('Saved in this browser')}
  catch{marksStatus('Session only. Download a copy below.')}
 }
 for(const redraw of outlierViews)redraw()
}
function chartControls(prefix,redraw){
 const el=id=>document.getElementById(prefix+id);
 const avg=el('Average'),mode=el('Window'),hide=el('Hide'),toggle=el('Toggle');
 let selected=null,channel,visible=[],temporal;
 outlierViews.add(redraw);
 const id=r=>(Array.isArray(r)?r[14]:r.sample_id)+':'+channel;
 function select(row,label=''){
  selected=row;
  const marked=row&&marks.has(id(row));
  hide.disabled=!row;
  hide.textContent=marked?'Unmark outlier':'Mark outlier';
  el('Selection').textContent=row?label:'Select a dot to mark an outlier.';
 }
 function filter(rows,key,time=true){
  if(channel!==channelNames[key])selected=null;
  channel=channelNames[key];temporal=time;
  let count=0;
  visible=rows.filter(r=>{
   if(!marks.has(id(r)))return true;
   count++;return !hideMarks
  });
  toggle.checked=hideMarks;
  el('Count').textContent='Hide marked outliers ('+count+')';
  if(!visible.includes(selected))select(null);
  el('Controls').hidden=!rows.length;
  el('AverageLabel').hidden=!visible.length;
  mode.hidden=!time||!avg.checked;
  return visible
 }
 hide.onclick=()=>{
  if(!selected||hide.disabled)return;
  const key=id(selected);
  if(marks.has(key))marks.delete(key);else marks.add(key);
  select(null);persistMarks()
 };
 toggle.onchange=()=>{hideMarks=toggle.checked;select(null);persistMarks()};
 el('Save').onclick=()=>{
  const link=document.createElement('a');
  link.download='outliers.json';link.href=URL.createObjectURL(new Blob([snapshotMarks()],{type:'application/json'}));
  link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)
 };
 el('Load').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{applyMarks(JSON.parse(await file.text()));select(null);persistMarks()}
  catch{marksStatus('Invalid outliers file. No marks changed.')}
  e.target.value=''
 };
 avg.onchange=mode.onchange=()=>{mode.hidden=!temporal||!avg.checked;redraw()};
 function meanLine(ctx,value,seconds,X,Y,left,right,gap,series=()=>0){
  if(!avg.checked||!visible.length)return;
  ctx.save();ctx.strokeStyle=light?'#8a2681':'#f5a5ff';ctx.lineWidth=2.3;
  ctx.beginPath();
  if(!temporal||mode.value==='overall'){
   const y=Y(visible.reduce((n,r)=>n+value(r),0)/visible.length);
   ctx.moveTo(left,y);ctx.lineTo(right,y);
  }else{
   for(const [t,v,start] of rollingMeans(visible,value,seconds,gap,series)){
    if(start)ctx.moveTo(X(t),Y(v));else ctx.lineTo(X(t),Y(v))
   }
  }
  ctx.stroke();ctx.restore()
 }
 function highlight(ctx,row,x,y){
  if(hideMarks||!marks.has(id(row)))return;
  ctx.save();ctx.strokeStyle=light?'#b54100':'#ffbb55';ctx.lineWidth=2;
  ctx.beginPath();ctx.arc(x,y,4.5,0,Math.PI*2);ctx.stroke();ctx.restore()
 }
 function ring(ctx,row,x,y){
  if(selected!==row)return;
  ctx.save();ctx.beginPath();ctx.arc(x,y,6,0,Math.PI*2);
  ctx.strokeStyle=light?'#101733':'#fff';ctx.lineWidth=2;ctx.stroke();ctx.restore()
 }
 return {filter,select,meanLine,highlight,ring,selected:()=>selected,off:()=>{el('Controls').hidden=true;select(null)}}
}
function* rollingMeans(rows,value,seconds,gap,series=()=>0){
 let first=0,total=0;
 for(let i=0;i<rows.length;i++){
  const r=rows[i],t=seconds(r),prev=rows[i-1];
  const start=!prev||series(prev)!==series(r)||t-seconds(prev)>gap||t<seconds(prev);
  if(start){first=i;total=0}
  while(first<i&&t-seconds(rows[first])>=60)total-=value(rows[first++]);
  total+=value(r);
  yield [t,total/(i-first+1),start]
 }
}
