(function () {
  'use strict';
  const catalog=window.UenoMediaCatalog||{}, images=new Map();
  function key(id){return String(id||'').replace(/^https:\/\/w3id\.org\/ueno-case\/id\//,'').replace(/^ucr:/,'').replace(/^(person|org|auth):/,'$1/');}
  function get(id){return catalog[key(id)];}
  function cropRect(m,w,h){
    const [cx,cy,height]=m.crop||[50,50,100],side=Math.min(w,h,h*height/100);
    return [Math.max(0,Math.min(w-side,w*cx/100-side/2)),Math.max(0,Math.min(h-side,h*cy/100-side/2)),side,side];
  }
  function loaded(id,callback){
    let entry=images.get(key(id));
    if(!entry){entry={image:new Image(),ready:false,callbacks:new Set()};images.set(key(id),entry);entry.image.onload=()=>{entry.ready=true;entry.callbacks.forEach(fn=>fn(entry.image));entry.callbacks.clear();};entry.image.onerror=()=>entry.callbacks.clear();entry.image.src='/media/'+get(id).file;}
    if(entry.ready){if(callback)callback(entry.image);}else if(callback)entry.callbacks.add(callback);
    return entry;
  }
  function portrait(id){
    const m=get(id),ns='http://www.w3.org/2000/svg',frame=document.createElementNS(ns,'svg'),im=document.createElementNS(ns,'image');
    frame.classList.add('entity-portrait');frame.setAttribute('role','img');frame.setAttribute('aria-label',m.name);frame.setAttribute('viewBox','0 0 1 1');frame.setAttribute('preserveAspectRatio','xMidYMid meet');frame.style.background=m.background||'#eef2f0';
    im.setAttribute('href','/media/'+m.file);frame.append(im);
    loaded(id,source=>{im.setAttribute('width',source.naturalWidth);im.setAttribute('height',source.naturalHeight);frame.setAttribute('viewBox',cropRect(m,source.naturalWidth,source.naturalHeight).join(' '));});return frame;
  }
  function avatar(id,label){
    const m=get(id),box=document.createElement('span');box.className='entity-avatar '+(m?m.kind:'initials');
    box.textContent=(label||m?.name||'?').split(/\s+/).filter(Boolean).slice(0,2).map(s=>s[0]).join('');box.setAttribute('aria-hidden','true');
    if(m){box.style.background=m.background||'#fff';if(m.kind==='portrait'){box.append(portrait(id));}else{const img=document.createElement('img');img.src='/media/'+m.file;img.alt='';img.loading='lazy';img.onerror=()=>img.remove();box.append(img);}}
    return box;
  }
  function card(id){
    const m=get(id);if(!m)return null;
    const f=document.createElement('figure');f.className='entity-photo '+m.kind;
    const image=m.kind==='portrait'?portrait(id):document.createElement('img');if(m.kind==='logo'){image.src='/media/'+m.file;image.alt=m.name+' logo';image.style.background=m.background||'#fff';image.loading='lazy';}
    const caption=document.createElement('figcaption'),name=document.createElement('strong');name.textContent=m.name;
    const credit=document.createElement('a');credit.href=m.source_url;credit.target='_blank';credit.rel='noopener noreferrer';credit.textContent=m.credit;credit.title='Image source · checked '+m.verified;
    caption.append(name,credit);f.append(image,caption);return f;
  }
  function draw(ctx,id,x,y,r,redraw){
    const m=get(id);if(!m)return;
    const entry=loaded(id);if(!entry.ready){if(redraw)entry.callbacks.add(redraw);return;}
    if(m.kind==='portrait'){const rect=cropRect(m,entry.image.naturalWidth,entry.image.naturalHeight);ctx.save();ctx.clip();ctx.drawImage(entry.image,...rect,x-r,y-r,r*2,r*2);ctx.restore();return;}
    const im=entry.image,scale=(m.kind==='logo'?Math.min:Math.max)(2*r/im.width,2*r/im.height),w=im.width*scale,h=im.height*scale;
    const focus=(m.position||'50% 50%').split(' ').map(parseFloat);
    ctx.save();ctx.clip();ctx.fillStyle=m.background||'#fff';ctx.fillRect(x-r,y-r,r*2,r*2);ctx.drawImage(im,x-r+(2*r-w)*(focus[0]/100),y-r+(2*r-h)*(focus[1]/100),w,h);ctx.restore();
  }
  function svgPortrait(g,id,r,ns){
    const m=get(id);if(!m)return;
    const clip=document.createElementNS(ns,'clipPath'),circle=document.createElementNS(ns,'circle');clip.id='portrait-'+key(id).replace(/[^a-z0-9]/gi,'-');circle.setAttribute('r',r);clip.append(circle);g.append(clip);
    if(m.kind==='portrait'){const holder=document.createElementNS(ns,'g');holder.setAttribute('clip-path','url(#'+clip.id+')');const image=portrait(id);image.setAttribute('x',-r);image.setAttribute('y',-r);image.setAttribute('width',r*2);image.setAttribute('height',r*2);holder.append(image);g.append(holder);return;}
    const background=document.createElementNS(ns,'circle');background.setAttribute('r',r);background.setAttribute('fill',m.background||'#fff');g.append(background);
    const image=document.createElementNS(ns,'image');image.setAttribute('href','/media/'+m.file);image.setAttribute('x',-r);image.setAttribute('y',-r);image.setAttribute('width',r*2);image.setAttribute('height',r*2);image.setAttribute('preserveAspectRatio','xMidYMid meet');image.setAttribute('clip-path','url(#'+clip.id+')');g.append(image);
  }
  const media={get,avatar,card,draw,svgPortrait,cropRect};window.UenoMedia=media;
  if(!window.UC)return;
  const UC=window.UC;UC.media=media;
  const party=UC.ui.party;UC.ui.party=function(id,label){const el=party(id,label);if(UC.resolve(id))el.prepend(avatar(id,label||UC.label(id)));return el;};
  const open=UC.prov.open;UC.prov.open=function(ref,opts){const result=open(ref,opts);const p=typeof ref==='string'&&UC.resolve(ref);if(p&&UC.isParty(p)){const photo=card(p['@id']);if(photo)document.getElementById('drawer-body').prepend(photo);}return result;};
  const sections={overview:Object.keys(catalog),rey:['person/julio-rey'],gustale:['person/juan-manuel-gustale'],compare:['person/julio-rey','person/juan-manuel-gustale'],missing:['org/ueno-bank','org/grupo-vazquez','org/itti'],flows:['org/ueno-bank','org/grupo-vazquez','org/itti'],analysis:Object.keys(catalog)};
  media.decorate=function(root,view){
    const ids=sections[view];if(!ids)return;
    const strip=document.createElement('section');strip.className='entity-gallery';strip.setAttribute('aria-label',UC.L('People and organizations · image sources','Personas y organizaciones · fuentes de imágenes'));
    const collection=view==='overview'||view==='analysis';
    let expanded=false,query='',kind='all';
    const grid=document.createElement('div');grid.className='entity-gallery-grid';
    function render(){
      grid.replaceChildren();
      const matching=ids.filter(id=>get(id)&&UC.resolve('ucr:'+id)&&(kind==='all'||get(id).kind===kind)&&get(id).name.toLocaleLowerCase().includes(query.toLocaleLowerCase()));
      (collection&&!expanded?matching.slice(0,12):matching).forEach(id=>{const f=card(id);const name=f.querySelector('strong'),button=document.createElement('button');button.className='linklike';button.type='button';button.textContent=name.textContent;button.onclick=()=>UC.go('people',{sel:'ucr:'+id});name.replaceWith(button);grid.append(f);});
      if(!matching.length){const empty=document.createElement('p');empty.textContent=UC.L('No matching images.','No hay imágenes coincidentes.');grid.append(empty);}
    }
    if(collection){
      const controls=document.createElement('div');controls.className='entity-gallery-controls';
      const heading=document.createElement('strong');heading.textContent=UC.L('Portraits & logos','Retratos y logotipos')+' · '+ids.length+' / '+UC.db.parties.length;
      const toggle=document.createElement('button');toggle.type='button';toggle.textContent=UC.L('Browse all images','Ver todas las imágenes');toggle.setAttribute('aria-expanded','false');
      const search=document.createElement('input');search.type='search';search.placeholder=UC.L('Search people and organizations','Buscar personas y organizaciones');search.setAttribute('aria-label',search.placeholder);search.hidden=true;search.oninput=()=>{query=search.value;render();};
      const filter=document.createElement('select');filter.hidden=true;filter.setAttribute('aria-label',UC.L('Image type','Tipo de imagen'));
      [['all',UC.L('All images','Todas')],['portrait',UC.L('People','Personas')],['logo',UC.L('Organizations','Organizaciones')]].forEach(([value,label])=>{const o=document.createElement('option');o.value=value;o.textContent=label;filter.append(o);});filter.onchange=()=>{kind=filter.value;render();};
      toggle.onclick=()=>{expanded=!expanded;toggle.setAttribute('aria-expanded',String(expanded));toggle.textContent=expanded?UC.L('Show fewer','Ver menos'):UC.L('Browse all images','Ver todas las imágenes');search.hidden=filter.hidden=!expanded;query='';search.value='';kind='all';filter.value='all';render();};
      controls.append(heading,toggle,search,filter);strip.append(controls);
    }
    strip.append(grid);render();
    if(grid.children.length){const anchor=view==='missing'?root.querySelector('.disclaimer'):view==='overview'?root.querySelector('.hero')?.nextSibling:root.children[1];root.insertBefore(strip,anchor||null);}
  };
})();
