// Scale only the visible measurements. Keep the original values for inspection.
function readingScale(values, signed=false){
 let min=Infinity,max=-Infinity;
 for(const value of values){
  if(!Number.isFinite(value))continue;
  min=Math.min(min,value);max=Math.max(max,value)
 }
 if(min===Infinity)return null;
 const margin=(max-min||Math.abs(max)||1)*.06;
 const low=signed||min<0?min-margin:Math.max(0,min-margin),high=max+margin;
 const span=high-low;
 const precision=Math.max(0,Math.min(15,2-Math.floor(Math.log10(span))));
 function format(value){
  if(Math.abs(value)<span*1e-12)return '0';
  if(Math.abs(value)>=1e6||Math.abs(value)<.0001){
   return value.toExponential(Math.min(14,Math.max(2,Math.ceil(Math.log10(Math.abs(value)/span))+2)))
  }
  return String(Number(value.toFixed(precision)))
 }
 return {min,max,low,high,format,ratio:value=>(value-low)/span,tick:f=>format(low+f*span)}
}
