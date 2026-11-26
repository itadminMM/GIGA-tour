(function(global){
  'use strict';
  const source=new URL('.',document.currentScript.src);
  function mount(target,options={}){
    const host=typeof target==='string'?document.querySelector(target):target;
    if(!host)throw new Error('GigaCampus: mount element was not found.');
    const url=new URL('index.html',options.baseUrl||source);
    url.searchParams.set('hostOrigin',location.origin);
    if(options.reducedMotion)url.searchParams.set('motion','reduce');
    const frame=document.createElement('iframe');
    frame.src=url.href;frame.title=options.title||'Giga Mines campus tour';
    frame.loading=options.loading||'lazy';frame.allow='fullscreen';
    frame.style.cssText='display:block;width:100%;height:'+ (options.height||'min(76vw,800px)')+';min-height:420px;border:0;border-radius:inherit;';
    host.appendChild(frame);
    const receive=e=>{if(e.source===frame.contentWindow&&e.origin===url.origin&&e.data?.type==='giga-campus:state')options.onStateChange?.(e.data.state,e.data.destination)};
    window.addEventListener('message',receive);
    return {iframe:frame,visit(destination){frame.contentWindow?.postMessage({type:'giga-campus:visit',destination},url.origin)},reset(){frame.contentWindow?.postMessage({type:'giga-campus:reset'},url.origin)},destroy(){window.removeEventListener('message',receive);frame.remove()}};
  }
  global.GigaCampus={mount};
})(window);
