(function(){
  'use strict';
  var UC=window.UC,h=UC.h,L=UC.L;
  UC.currentFinance={card:function(d,compact){
    var box=h('section',{class:'card current-finance',role:'note'},h('div',{class:'eyebrow'},UC.px(d,'title')+' · '+d.as_of),h('div',{class:'mm-big'},L('About ','Unos ')+UC.fmt.money(d.central,d.currency,{compact:true})),h('p',{class:'small muted'},UC.px(d,'attribution')),h('p',null,UC.px(d,'plain')));
    if(!compact){box.appendChild(h('p',null,UC.px(d,'comparison')));box.appendChild(h('details',null,h('summary',null,L('Measurement and open questions','Medición y preguntas pendientes')),h('p',null,UC.px(d,'open_question'))));}
    var sources=h('div',{class:'finance-sources'});d.sources.forEach(function(s){sources.appendChild(h('a',{href:s.url,target:'_blank',rel:'noopener noreferrer',title:s.supports},s.title));});box.appendChild(sources);
    if(compact)box.appendChild(h('a',{class:'btn sm',href:'#missing'},L('View the current report and historical model','Ver el informe actual y el modelo histórico')));
    return box;
  },historical:function(d){return h('div',{class:'historical-finance'},h('b',null,L('Historical model · 20 November 2026','Modelo histórico · 20 de noviembre de 2026')),h('p',null,UC.px(d,'comparison')));}};
})();
