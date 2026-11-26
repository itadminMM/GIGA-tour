// Plays the pre-rendered campus journeys. Rest frames are high-resolution stills; the moves between them are
// videos whose first and last frames are those same stills, so every swap lands on an identical picture.
// Every destination starts from the same overview frame, so any building can be entered from the campus view.
import {createTiming,type TimingOptions} from './timing';

export type Phase='loading'|'overview'|'entering'|'interior'|'exiting'|'error';
type Sized={small:string;large:string};
export type Destination={
  id:string;
  hotspot:{x:number;y:number};          // label anchor, as a fraction of the overview frame
  hall?:[number,number][];              // building outline in the overview frame (clickable)
  interior:Sized;enter:Sized;exit:Sized;
  alt:string;
  interiorStart?:number;               // source-video fraction at the physical doorway
};
export type SceneData={
  aspect:number;                        // width / height of every rendered frame
  coverMinAspect?:number;               // narrower viewports show a centre-cropped band instead of filling the screen
  overview:Sized;overviewAlt:string;
  duration:number;                      // seconds per journey, used for the safety timeout
  destinations:Destination[];
  timing?:TimingOptions;
};
export type Label={id:string;x:number;y:number;visible:boolean};
export type Journey={visit:(id:string|null,reduced:boolean)=>void;prefetch:(id:string)=>void;setReduced:(reduced:boolean)=>void;dispose:()=>void};
type Callbacks={
  state:(phase:Phase,current:string|null)=>void;
  labels:(labels:Label[])=>void;
  notice:(message:string)=>void;
  hover:(id:string|null)=>void;
  select:(id:string)=>void;
};

const FADE=450;
const CHAIN_RATE=1.25;                  // building-to-building moves play out and in faster (on top of the 2x flight)
const SVG='http://www.w3.org/2000/svg';

export async function createJourney(host:HTMLElement,data:SceneData,base:string,cb:Callbacks,options:{stillsOnly?:boolean;reduced?:boolean}={}):Promise<Journey>{
  const conn=(navigator as Navigator&{connection?:{saveData?:boolean}}).connection;
  const large=!conn?.saveData&&host.clientWidth*Math.min(devicePixelRatio||1,2)>1500;
  const pick=(m:Sized)=>base+(large?m.large:m.small);
  const byId=new Map(data.destinations.map(d=>[d.id,d]));
  const timings=new Map(data.destinations.map(d=>[d.id,createTiming(d.interiorStart??.7,data.timing)]));
  const lifetime=new AbortController();
  const stage=document.createElement('div');stage.className='stage';
  const still=(m:Sized,alt:string,z:number)=>{
    const i=new Image();i.alt=alt;i.decoding='async';i.draggable=false;i.style.zIndex=String(z);
    // A missing high-resolution still falls back to the smaller one before giving up.
    i.addEventListener('error',()=>{if(large&&!i.dataset.fell){i.dataset.fell='1';i.src=base+m.small}else i.dataset.failed='1'});
    i.src=pick(m);stage.appendChild(i);return i;
  };
  const overview=still(data.overview,data.overviewAlt,1);
  const interiors=new Map<string,HTMLImageElement>();
  function interiorOf(id:string){
    let i=interiors.get(id);
    if(!i){const d=byId.get(id)!;i=still(d.interior,d.alt,2);i.style.opacity='0';interiors.set(id,i)}
    return i;
  }
  const svg=document.createElementNS(SVG,'svg');svg.setAttribute('viewBox','0 0 1 1');svg.setAttribute('preserveAspectRatio','none');svg.setAttribute('aria-hidden','true');svg.classList.add('hall-target');
  for(const d of data.destinations)if(d.hall?.length){
    const p=document.createElementNS(SVG,'polygon');p.setAttribute('points',d.hall.map(q=>q.join(',')).join(' '));p.dataset.id=d.id;
    p.addEventListener('click',()=>cb.select(d.id));p.addEventListener('pointerenter',()=>{cb.hover(d.id);api.prefetch(d.id)});p.addEventListener('pointerleave',()=>cb.hover(null));
    svg.appendChild(p);
  }
  stage.appendChild(svg);host.appendChild(stage);

  let phase:Phase='loading',current:string|null=null,disposed=false,width=1,height=1,box={left:0,top:0,w:1,h:1};
  const mark=(p:Phase,id:string|null)=>{phase=p;current=id;cb.state(p,id);placeLabels();stage.classList.toggle('is-overview',p==='overview')};
  function layout(){
    width=host.clientWidth||1;height=host.clientHeight||1;
    const a=width/height,A=data.aspect;let w:number,h:number;
    if(a>=(data.coverMinAspect??1.15)){if(a>A){w=width;h=width/A}else{h=height;w=height*A}}
    // Portrait: a taller, centre-cropped band keeps the subject legible without filling the whole screen.
    else{h=Math.min(Math.max(width/A,height*.42),width/A*1.45);w=h*A;if(h>height){h=height;w=height*A}}
    box={left:(width-w)/2,top:(height-h)/2,w,h};
    Object.assign(stage.style,{left:box.left+'px',top:box.top+'px',width:w+'px',height:h+'px'});
    placeLabels();
  }
  function placeLabels(){
    cb.labels(data.destinations.map(d=>{
      const x=box.left+d.hotspot.x*box.w,y=box.top+d.hotspot.y*box.h;
      return {id:d.id,x,y,visible:phase==='overview'&&x>14&&x<width-14&&y>40&&y<height-40};
    }));
  }
  const resize=new ResizeObserver(layout);resize.observe(host);layout();

  // Load events rather than decode(): decode() can stay pending while the page is in a background tab.
  const loaded=(i:HTMLImageElement)=>new Promise<void>((resolve,reject)=>{
    if(i.complete&&i.naturalWidth)return resolve();
    if(i.dataset.failed||lifetime.signal.aborted)return reject(new Error('The selected view could not be loaded.'));
    const done=(error?:Error)=>{clearTimeout(timer);i.removeEventListener('load',onLoad);i.removeEventListener('error',onError);lifetime.signal.removeEventListener('abort',onAbort);error?reject(error):resolve()};
    const onLoad=()=>done();
    const onError=()=>{if(i.dataset.failed)done(new Error('The selected view could not be loaded. Please reload to retry.'))};
    const onAbort=()=>done(new Error('Tour closed.'));
    const timer=setTimeout(()=>done(new Error('The selected view is taking too long to load. Please try again.')),20000);
    i.addEventListener('load',onLoad);i.addEventListener('error',onError);lifetime.signal.addEventListener('abort',onAbort,{once:true});
  });
  // Journeys per destination, created and downloaded only when a visitor shows interest in that building.
  type Clip={v:HTMLVideoElement;ready:Promise<boolean>|null;m:Sized};
  const clips=new Map<string,Clip>();
  function clip(key:string,m:Sized):Clip{
    let c=clips.get(key);
    if(!c){
      const v=document.createElement('video');v.muted=true;v.playsInline=true;v.preload='auto';v.disablePictureInPicture=true;v.setAttribute('disableremoteplayback','');v.setAttribute('aria-hidden','true');v.tabIndex=-1;v.style.zIndex='3';v.style.opacity='0';stage.appendChild(v);
      c={v,ready:null,m};clips.set(key,c);
    }
    return c;
  }
  function load(c:Clip):Promise<boolean>{
    if(!c.ready)c.ready=new Promise<boolean>(resolve=>{
      const v=c.v,done=(ok:boolean)=>{clearTimeout(timer);v.removeEventListener('canplaythrough',ready);v.removeEventListener('error',failed);lifetime.signal.removeEventListener('abort',failed);resolve(ok)};
      const ready=()=>done(true),failed=()=>done(false);
      const timer=setTimeout(()=>done(v.readyState>=3),20000);
      if(disposed){done(false);return}
      v.addEventListener('canplaythrough',ready,{once:true});v.addEventListener('error',failed,{once:true});lifetime.signal.addEventListener('abort',failed,{once:true});
      v.src=pick(c.m);
    });
    return c.ready;
  }
  const enterClip=(id:string)=>clip(id+':enter',byId.get(id)!.enter),exitClip=(id:string)=>clip(id+':exit',byId.get(id)!.exit);

  try{await loaded(overview)}catch{resize.disconnect();stage.remove();throw new Error('The campus view could not be loaded.')}
  // Let the large still finish decoding so the interface never appears over an empty frame (capped: decode() can
  // stall in background tabs).
  await Promise.race([overview.decode().catch(()=>{}),new Promise(r=>setTimeout(r,1500))]);
  mark('overview',null);

  function show(el:Element&ElementCSSInlineStyle,visible:boolean,fade=false):Promise<void>{
    const target=visible?'1':'0';
    if(!fade||el.style.opacity===target||getComputedStyle(el).opacity===target){el.style.transition='none';el.style.opacity=target;return Promise.resolve()}
    return new Promise<void>(resolve=>{
      const end=()=>{clearTimeout(t);el.removeEventListener('transitionend',onEnd);resolve()};
      const onEnd=(e:Event)=>{if((e as TransitionEvent).propertyName==='opacity')end()};
      const t=setTimeout(end,FADE+400);el.addEventListener('transitionend',onEnd);
      el.style.transition=`opacity ${FADE}ms ease`;el.style.opacity=target;
    });
  }
  // Cross-fade between stills: the incoming one is raised above the outgoing one and faded in.
  async function dissolve(from:HTMLElement,to:HTMLElement){
    to.style.zIndex='2';from.style.zIndex='1';show(to,false);void to.offsetWidth;await show(to,true,true);show(from,false);
  }
  async function play(v:HTMLVideoElement,from:HTMLImageElement,to:HTMLImageElement,rate:number,id:string,exiting:boolean){
    if(v.currentTime!==0)v.currentTime=0;
    const timing=timings.get(id)!;
    let raf=0;
    const updateRate=()=>{
      if(disposed)return;
      const duration=Number.isFinite(v.duration)&&v.duration>0?v.duration:data.duration;
      v.playbackRate=timing.rate(v.currentTime/duration,exiting,rate);
      raf=requestAnimationFrame(updateRate);
    };
    updateRate();
    try{
    await v.play();
    await new Promise<void>(r=>{const rv=v as HTMLVideoElement&{requestVideoFrameCallback?:(f:()=>void)=>number};rv.requestVideoFrameCallback?rv.requestVideoFrameCallback(()=>r()):v.addEventListener('playing',()=>r(),{once:true});setTimeout(r,800)});
    show(v,true);show(from,false);
    if(disposed)return;
    await new Promise<void>((resolve,reject)=>{
      const done=(error?:Error)=>{clearInterval(watch);v.removeEventListener('ended',end);v.removeEventListener('error',fail);lifetime.signal.removeEventListener('abort',abort);error?reject(error):resolve()};
      const end=()=>done();const fail=()=>done(new Error('Journey playback failed.'));const abort=()=>done(new Error('Tour closed.'));
      let lastTime=v.currentTime,lastProgress=performance.now();
      const watch=setInterval(()=>{
        if(document.hidden){lastProgress=performance.now();return}
        if(v.currentTime>lastTime+.005){lastTime=v.currentTime;lastProgress=performance.now()}
        else if(performance.now()-lastProgress>5000)fail();
      },500);
      v.addEventListener('ended',end,{once:true});v.addEventListener('error',fail,{once:true});lifetime.signal.addEventListener('abort',abort,{once:true});
      if(v.ended)end();
    });
    if(disposed)return;
    to.style.zIndex='2';from.style.zIndex='1';show(to,true);await show(v,false,true);
    }finally{cancelAnimationFrame(raf);v.pause();v.currentTime=0;v.playbackRate=1}
  }
  // One leg of a journey. Falls back to a cross-fade when motion is reduced or the video cannot be used in time.
  async function leg(c:Clip|null,from:HTMLImageElement,to:HTMLImageElement,reduced:boolean,rate:number,id:string,exiting=false){
    await loaded(to);
    if(disposed)return;
    if(reduced||!c)return dissolve(from,to);
    const ready=await load(c);
    if(disposed)return;
    if(ready===false){cb.notice('An animated journey could not load, so the tour changed views directly.');return dissolve(from,to)}
    try{await play(c.v,from,to,rate,id,exiting)}catch{if(disposed)return;show(from,true);show(c.v,false);cb.notice('An animated journey could not play, so the tour changed views directly.');await dissolve(from,to)}
  }
  let busy=false;
  const api:Journey={
    async visit(id,reduced){
      if(disposed||busy||phase==='loading'||phase==='error')return;
      if(id!==null&&!byId.has(id))return;
      if(id===current&&phase==='interior')return;
      if(id===null&&phase==='overview')return;
      options.reduced=reduced;busy=true;const stillsOnly=!!options.stillsOnly;
      let resting=current;
      try{
        if(phase==='interior'&&current){
          // Leave the building first; going straight to another one plays both legs faster.
          const from=current,next=id;
          if(next)api.prefetch(next);
          mark('exiting',next);
          await leg(stillsOnly?null:exitClip(from),interiorOf(from),overview,reduced,next?CHAIN_RATE:1,from,true);
          if(disposed)return;
          resting=null;
          if(!next){mark('overview',null);return}
          mark('entering',next);
          const to=interiorOf(next);
          await leg(stillsOnly?null:enterClip(next),overview,to,reduced,CHAIN_RATE,next);
          if(!disposed){mark('interior',next);if(!stillsOnly&&!reduced)load(exitClip(next))}
          return;
        }
        if(id&&phase==='overview'){
          mark('entering',id);
          const to=interiorOf(id);
          await leg(stillsOnly?null:enterClip(id),overview,to,reduced,1,id);
          if(!disposed){mark('interior',id);if(!stillsOnly&&!reduced)load(exitClip(id))}
        }
      }catch(error){if(!disposed){cb.notice(error instanceof Error?error.message:'The selected view could not load.');mark(resting?'interior':'overview',resting)}}finally{busy=false}
    },
    prefetch(id){
      if(options.stillsOnly||!byId.has(id))return;
      interiorOf(id);if(!options.reduced)load(enterClip(id));
    },
    // The motion toggle applies at once, so hovering a building stops fetching its video as soon as motion is reduced.
    setReduced(reduced){options.reduced=reduced},
    dispose(){disposed=true;lifetime.abort();resize.disconnect();for(const c of clips.values()){c.v.pause();c.v.playbackRate=1;c.v.removeAttribute('src');c.v.load()}stage.remove()}
  };
  return api;
}
