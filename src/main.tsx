import React,{useEffect,useRef,useState} from 'react';
import {createRoot} from 'react-dom/client';
import {createJourney,type Journey,type Label,type Phase,type SceneData} from './journey';
import './style.css';

type Place={id:string;label:string;subtitle:string;description:string;capabilities:string[]};
type Content={caption:string;note:string;destinations:Place[]};
const num=(i:number)=>String(i+1).padStart(2,'0');
const Arrow=({back=false}:{back?:boolean})=><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true" style={{transform:back?'rotate(180deg)':undefined}}><path d="M4 12h15m-6-6 6 6-6 6"/></svg>;
const Corner=()=><svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><path d="M7 17 17 7M8 7h9v9"/></svg>;

function App(){
  const params=new URLSearchParams(location.search);
  const [content,setContent]=useState<Content|null>(null),[data,setData]=useState<SceneData|null>(null);
  const [phase,setPhase]=useState<Phase>('loading'),[current,setCurrent]=useState<string|null>(null);
  const [labels,setLabels]=useState<Label[]>([]),[hover,setHover]=useState<string|null>(null);
  const [error,setError]=useState(''),[details,setDetails]=useState(false);
  const [fallback]=useState(params.get('fallback')==='1');
  const [reduced,setReduced]=useState(params.get('motion')==='reduce'||matchMedia('(prefers-reduced-motion: reduce)').matches);
  const host=useRef<HTMLDivElement>(null),scene=useRef<Journey|null>(null),detailsButton=useRef<HTMLButtonElement>(null),dock=useRef<HTMLElement>(null);
  const moving=phase==='entering'||phase==='exiting',inside=phase==='interior';
  const place=content?.destinations.find(d=>d.id===current)??null,index=content&&place?content.destinations.indexOf(place):-1;
  const hostOrigin=useRef<string|null>(null);
  useEffect(()=>{const value=params.get('hostOrigin');if(value){try{const url=new URL(value);if(/^https?:$/.test(url.protocol)&&url.origin===value)hostOrigin.current=value}catch{}}},[]);
  useEffect(()=>{if(hostOrigin.current&&parent!==window)parent.postMessage({type:'giga-campus:state',state:phase,destination:current},hostOrigin.current)},[phase,current]);
  useEffect(()=>{
    const controller=new AbortController();
    Promise.all(['./content.json','./assets/scene.json'].map(url=>fetch(url,{signal:controller.signal}).then(r=>{if(!r.ok)throw Error('The tour could not be loaded. Please reload the page.');return r.json()}))).then(([c,d])=>{setContent(c);setData(d)}).catch(e=>{if(e.name!=='AbortError'){setError(e.message);setPhase('error')}});
    return()=>controller.abort();
  },[]);
  const reducedRef=useRef(reduced);
  useEffect(()=>{reducedRef.current=reduced;scene.current?.setReduced(reduced)},[reduced]);
  // A notice about one journey clears after a few seconds instead of staying for the rest of the visit.
  useEffect(()=>{if(!error||phase==='error')return;const t=setTimeout(()=>setError(''),8000);return()=>clearTimeout(t)},[error,phase]);
  const visitRef=useRef<(id:string|null)=>void>(()=>{});
  useEffect(()=>{
    if(!data||!host.current)return;
    let cancelled=false;
    createJourney(host.current,data,'./assets/',{
      state:(p,id)=>{if(!cancelled){setPhase(p);setCurrent(id)}},
      labels:l=>{if(!cancelled)setLabels(l)},
      notice:m=>{if(!cancelled)setError(m)},
      hover:id=>{if(!cancelled)setHover(id)},
      select:id=>visitRef.current(id),
    },{stillsOnly:fallback,reduced}).then(j=>{if(cancelled)j.dispose();else{scene.current=j;j.setReduced(reducedRef.current)}}).catch((e:Error)=>{if(!cancelled){setError(e.message||'The tour could not be loaded.');setPhase('error')}});
    return()=>{cancelled=true;scene.current?.dispose();scene.current=null};
  },[data,fallback]);
  function visit(id:string|null){if(moving||phase==='loading'||phase==='error')return;setDetails(false);scene.current?.visit(id,reduced)}
  visitRef.current=visit;
  const prefetch=(id:string)=>scene.current?.prefetch(id);
  useEffect(()=>{
    const key=(e:KeyboardEvent)=>{if(e.key==='Escape'){if(details){setDetails(false);detailsButton.current?.focus()}else if(inside)visit(null)}};
    const receive=(e:MessageEvent)=>{if(e.source!==parent||e.origin!==hostOrigin.current)return;if(e.data?.type==='giga-campus:visit')visit(typeof e.data.destination==='string'?e.data.destination:content?.destinations[0]?.id??null);if(e.data?.type==='giga-campus:reset')visit(null)};
    addEventListener('keydown',key);addEventListener('message',receive);return()=>{removeEventListener('keydown',key);removeEventListener('message',receive)};
  },[phase,details,reduced,content,current]);
  // After a move, keep keyboard focus in the tour (the menu was disabled while moving, which drops focus to the page).
  useEffect(()=>{if(!moving&&phase!=='loading'&&document.hasFocus()&&document.activeElement===document.body)dock.current?.querySelector<HTMLButtonElement>('.dock-item.active,[aria-current="true"]')?.focus({preventScroll:true})},[phase]);
  // Keep the active menu item in view on narrow screens. Only the menu scrolls: scrollIntoView would also scroll a
  // host page that embeds the tour.
  useEffect(()=>{
    const d=dock.current,el=d?.querySelector<HTMLElement>('[aria-current="true"]');if(!d||!el)return;
    const dr=d.getBoundingClientRect(),er=el.getBoundingClientRect();
    d.scrollTo({left:d.scrollLeft+er.left-dr.left-(d.clientWidth-er.width)/2,behavior:'smooth'});
  },[current,phase]);
  const nameOf=(id:string|null)=>content?.destinations.find(d=>d.id===id)?.label??'';
  const status=phase==='entering'?`Entering ${nameOf(current)}`:phase==='exiting'?(current?`On the way to ${nameOf(current)}`:'Returning to the campus'):inside?`Inside ${nameOf(current)}`:phase==='loading'?'Preparing the campus':phase==='error'?'Tour unavailable':'Campus overview';
  return <main className={`artifact ${inside?'is-inside':''} ${moving?'is-moving':''}`} data-state={phase} data-destination={current??''} aria-label="Giga Mines interactive campus">
    <div ref={host} className="scene-host"/>
    <div className="edge-shade"/>
    {content&&labels.map(l=>{const i=content.destinations.findIndex(d=>d.id===l.id),d=content.destinations[i];if(!d)return null;
      return <button key={l.id} className={'label'+(hover===l.id?' is-hover':'')} style={{transform:`translate(${l.x}px,${l.y}px) translate(-50%,-100%)`,visibility:l.visible?'visible':'hidden'}} tabIndex={l.visible?0:-1} aria-label={`Enter ${d.label}`} onClick={()=>visit(l.id)} onPointerEnter={()=>{setHover(l.id);prefetch(l.id)}} onPointerLeave={()=>setHover(null)} onFocus={()=>prefetch(l.id)}><span className="label-num">{num(i)}</span><span className="label-text">{d.label}</span><Corner/><i className="label-stem"/></button>})}
    {inside&&place&&<header className="interior-heading"><p className="eyebrow"><span>{num(index)}</span>{place.label}</p><h1>{place.subtitle}</h1><div className="heading-actions"><button ref={detailsButton} className="details-toggle" onClick={()=>setDetails(!details)} aria-expanded={details}>About this space <span aria-hidden="true">{details?'−':'+'}</span></button>{content&&<button className="details-toggle" onClick={()=>visit(content.destinations[(index+1)%content.destinations.length].id)}>Next: {content.destinations[(index+1)%content.destinations.length].label} <Arrow/></button>}</div></header>}
    {details&&place&&<aside className="detail-panel" aria-label={`${place.label} details`}><p>{place.description}</p><ul>{place.capabilities.map(c=><li key={c}>{c}</li>)}</ul></aside>}
    {phase==='loading'&&<div className="loading-state" role="status"><div className="loading-orbit"/><p>Preparing the campus</p></div>}
    {phase==='error'&&<div className="error-state" role="alert"><p>{error||'The tour is unavailable.'}</p><button className="reload" onClick={()=>location.reload()}>Reload the tour</button></div>}
    {moving&&<div className="journey-status" role="status"><span/>{status}</div>}
    {error&&phase!=='error'&&<div className="notice" role="status">{error}</div>}
    <div className="corner-tools"><button className={'motion-toggle'+(reduced?' selected':'')} onClick={()=>setReduced(!reduced)} disabled={moving} aria-pressed={reduced} title="Change views without the animated flight">Reduce motion <span className="toggle-track"><i/></span></button></div>
    <footer className="dock-wrap">
      <nav ref={dock} className="dock" aria-label="Campus destinations">
        <button className={'dock-item campus'+(!inside&&!moving?' active':'')} aria-current={!inside&&!moving?'true':undefined} onClick={()=>visit(null)} disabled={moving||phase==='loading'||phase==='error'}>{inside?<Arrow back/>:null}Campus</button>
        {content?.destinations.map((d,i)=><button key={d.id} className={'dock-item'+(current===d.id&&(inside||moving)?' active':'')} aria-current={current===d.id&&inside?'true':undefined} onClick={()=>visit(d.id)} onPointerEnter={()=>prefetch(d.id)} onFocus={()=>prefetch(d.id)} disabled={moving||phase==='loading'||phase==='error'}><span className="dock-num">{num(i)}</span>{d.label}</button>)}
      </nav>
      <p className="caption">{content?.caption??'Giga Mines'}<span aria-hidden="true"> · </span><span className="note">{content?.note}</span></p>
    </footer>
    <span className="sr-only" role="status" aria-live="polite">{status}{fallback?' · Still-image mode':''}</span>
  </main>;
}
createRoot(document.getElementById('root')!).render(<App/>);
