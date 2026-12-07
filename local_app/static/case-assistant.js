'use strict';
(() => {
  const loadedCommit=document.querySelector('meta[name="ueno-snapshot"]').content;
  let token='',previousFocus=null;
  const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text)n.textContent=text;return n;};
  const bar=el('div','ua-status');bar.setAttribute('role','status');
  const status=el('span','ua-status-text','Checking source freshness...');
  const refresh=el('button','btn','Check for updates');refresh.type='button';
  const reload=el('a','btn','Load updated case file');reload.href='/';reload.hidden=true;
  const open=el('button','btn ua-open','Ask the case');open.type='button';open.setAttribute('aria-expanded','false');open.setAttribute('aria-controls','ua-panel');
  bar.append(status,refresh,reload,open);document.querySelector('header.top').append(bar);
  const panel=el('aside','ua-panel');panel.id='ua-panel';panel.hidden=true;panel.setAttribute('aria-label','Case research assistant');
  const head=el('div','ua-panel-head'),title=el('strong',null,'Ask the case');
  const full=el('a',null,'Full workspace');full.href='/assistant/';full.target='_blank';full.rel='noopener';
  const close=el('button','btn','Close');close.type='button';close.setAttribute('aria-label','Close research assistant');
  head.append(title,full,close);
  const frame=el('iframe','ua-frame');frame.title='Ueno research workspace';
  panel.append(head,frame);document.body.append(panel);
  function show(){previousFocus=document.activeElement;panel.hidden=false;open.setAttribute('aria-expanded','true');document.body.classList.add('ua-panel-open');if(!frame.src)frame.src='/assistant/?embedded=1#ask';close.focus();}
  function hide(){panel.hidden=true;open.setAttribute('aria-expanded','false');document.body.classList.remove('ua-panel-open');previousFocus?.focus();}
  open.onclick=show;close.onclick=hide;
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!panel.hidden)hide();});
  window.addEventListener('message',e=>{if(e.origin===location.origin&&e.source===frame.contentWindow&&e.data?.type==='ueno-close-assistant')hide();});
  function render(data){
    const s=data.stats,f=data.freshness,changed=s.commit!==loadedCommit;
    const es=window.UC?.lang==='es';
    open.textContent=es?'Preguntar sobre el caso':'Ask the case';title.textContent=open.textContent;
    close.textContent=es?'Cerrar':'Close';full.textContent=es?'Abrir espacio completo':'Full workspace';
    reload.textContent=es?'Cargar expediente actualizado':'Load updated case file';reload.hidden=!changed;
    const checked=f.last_checked?new Date(f.last_checked).toLocaleString():es?'pendiente':'not yet';
    const state=f.running?(es?'Buscando novedades...':'Checking for updates...'):f.status==='error'?(es?'Fallo de actualizacion: ':'Update failed: ')+f.error:changed?(es?'Hay una version nueva.':'New data is ready.'):f.status==='current'&&!f.check_overdue?(es?'Actualizado con GitHub':'Matches GitHub main'):(es?'Vigencia sin verificar':'Freshness not verified');
    status.textContent=(changed?'':(es?'Datos al ':'Data through ')+(s.data_cutoff||'?')+' | '+s.latest.version+' | ')+state+' | '+(es?'Comprobado: ':'Checked: ')+checked;
    bar.classList.toggle('ua-warning',f.status==='error'||f.check_overdue||changed);
    refresh.disabled=f.running;refresh.textContent=f.running?(es?'Comprobando...':'Checking...'):(es?'Buscar novedades':'Check for updates');
  }
  async function check(){try{const r=await fetch('/api/freshness');if(!r.ok)throw Error();render(await r.json());}catch{status.textContent='Cannot reach the local server. This case file may be out of date.';bar.classList.add('ua-warning');}}
  refresh.onclick=async()=>{refresh.disabled=true;try{
    const b=await fetch('/api/bootstrap').then(r=>r.json());token=b.token;
    const r=await fetch('/api/refresh',{method:'POST',headers:{'Content-Type':'application/json','X-Ueno-Token':token},body:'{}'});
    if(!r.ok)throw Error('Refresh could not start.');await check();
  }catch(e){status.textContent=e.message;refresh.disabled=false;}};
  // Keep artifact language/theme/navigation owned by the repository's own scripts.
  document.querySelector('#lang').addEventListener('click',()=>check());
  check();setInterval(check,10000);
  if(location.hash==='#ask'){history.replaceState(null,'','#overview');show();}
})();
