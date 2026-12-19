let light=false,showTemperature=true;
try{
 const value=new URLSearchParams(window.location.search).get('temp');
 showTemperature=(value??localStorage.getItem('flight-temperature'))!=='0';
}catch{}
function preferences(){
 return '?theme='+(light?'light':'dark')+'&temp='+(showTemperature?'1':'0')
}
try{
 const pref=new URLSearchParams(window.location.search).get('theme')||localStorage.getItem('radiation-theme')||localStorage.getItem('frce-home-theme');
 light=pref==='light'
}catch{}
function setColors(){
 document.body.classList.toggle('light',light);
 document.body.classList.toggle('hide-temperature',!showTemperature);
 document.getElementById('theme').textContent=light?'☾  Dark mode':'☀  Light mode';
 for(const a of document.querySelectorAll('a[href]')){
  const href=a.getAttribute('href');
  if(!/\.html(?:[#?]|$)/i.test(href))continue;
  const [path,fragment]=href.split('#');
  a.setAttribute('href',path.split('?')[0]+preferences()+(fragment?'#'+fragment:''))
 }
}
setColors();
document.getElementById('theme').onclick=()=>{
 light=!light;setColors();
 try{localStorage.setItem('radiation-theme',light?'light':'dark')}catch{}
 if(typeof applyTheme==='function')applyTheme();
 if(typeof draw==='function')draw()
};
