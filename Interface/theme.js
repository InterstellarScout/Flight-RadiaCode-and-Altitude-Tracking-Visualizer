let light=false;
try{
 const pref=new URLSearchParams(window.location.search).get('theme')||localStorage.getItem('radiation-theme')||localStorage.getItem('frce-home-theme');
 light=pref==='light'
}catch{}
function setColors(){
 document.body.classList.toggle('light',light);
 document.getElementById('theme').textContent=light?'☾  Dark mode':'☀  Light mode';
 for(const a of document.querySelectorAll('a[href]')){
  const href=a.getAttribute('href');
  if(!/\.html(?:[#?]|$)/i.test(href))continue;
  const [path,fragment]=href.split('#');
  a.setAttribute('href',path.split('?')[0]+'?theme='+(light?'light':'dark')+(fragment?'#'+fragment:''))
 }
}
setColors();
document.getElementById('theme').onclick=()=>{
 light=!light;setColors();
 try{localStorage.setItem('radiation-theme',light?'light':'dark')}catch{}
 if(typeof applyTheme==='function')applyTheme();
 if(typeof draw==='function')draw()
};
