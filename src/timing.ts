// Re-time the existing videos in the player. No seeking, re-rendering or media re-encoding.
// The flight outside plays at exteriorRate, the part inside the building at interiorRate, with a smooth slow-down
// just before the doorway. Give exteriorRate directly, or durationScale (the share of the source duration the
// journey should take) to have the exterior rate solved for.
export type TimingOptions={exteriorRate?:number;durationScale?:number;interiorRate?:number};
const clamp=(x:number,a:number,b:number)=>Math.min(b,Math.max(a,x));
const smooth=(x:number)=>{const t=clamp(x,0,1);return t*t*(3-2*t)};

export function createTiming(interiorStart:number,options:TimingOptions={}){
  const boundary=clamp(interiorStart,.15,.95);
  const interior=clamp(options.interiorRate??1.02,1,1.1);
  // Ease down just before crossing the doorway: over ten percent of the source timeline for a small speed change,
  // up to twenty percent for a large one, so the slow-down never feels abrupt.
  const span=(exterior:number)=>clamp(.1*(exterior-interior)/.6,.1,.2);
  const blend=(p:number,exterior:number)=>{const w=span(exterior);return smooth((p-(boundary+.01-w))/w)};
  const at=(p:number,exterior:number)=>exterior+(interior-exterior)*blend(p,exterior);
  const wallTime=(exterior:number)=>{
    let sum=0;const steps=2000;
    for(let i=0;i<steps;i++)sum+=1/at((i+.5)/steps,exterior);
    return sum/steps;
  };
  let exterior:number;
  if(options.exteriorRate!==undefined)exterior=clamp(options.exteriorRate,interior,3);
  else{
    const scale=clamp(options.durationScale??.875,.8,1);
    let low=interior,high=3;
    for(let i=0;i<32;i++){const mid=(low+high)/2;if(wallTime(mid)>scale)low=mid;else high=mid}
    exterior=(low+high)/2;
  }
  return {
    exteriorRate:exterior,interiorRate:interior,durationScale:wallTime(exterior),
    rate(progress:number,exiting=false,multiplier=1){
      const p=clamp(progress,0,1);
      return at(exiting?1-p:p,exterior)*multiplier;
    },
  };
}
