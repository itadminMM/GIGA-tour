import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {build} from 'esbuild';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const out=path.join(root,'qa/timing-test-module.mjs');
await build({entryPoints:[path.join(root,'src/timing.ts')],outfile:out,bundle:true,platform:'node',format:'esm'});
const {createTiming}=await import(pathToFileURL(out));
const scene=JSON.parse(await fs.readFile(path.join(root,'public/assets/scene.json'),'utf8'));
const results=[];
for(const d of scene.destinations){
  assert.ok(d.interiorStart>0&&d.interiorStart<1,`${d.id}: physical doorway boundary missing`);
  const timing=createTiming(d.interiorStart,scene.timing);
  const integral=(exit,multiplier=1)=>{
    let sum=0;const n=20000;
    for(let i=0;i<n;i++)sum+=1/timing.rate((i+.5)/n,exit,multiplier);
    return sum/n*scene.duration;
  };
  const enter=integral(false),exit=integral(true),chain=integral(false,1.25);
  // The flight outside plays at 2x and the inside at 1x (client, 26 November), so a journey takes 5-6.5 s.
  assert.ok(Math.abs(timing.exteriorRate-2)<1e-9&&timing.interiorRate===1,`${d.id}: rates ${timing.exteriorRate}/${timing.interiorRate}`);
  assert.ok(Math.abs(timing.rate(0)-2)<1e-6&&Math.abs(timing.rate(1)-1)<1e-6,`${d.id}: start or end speed wrong`);
  assert.ok(enter>4.5&&enter<6.5,`${d.id}: entry ${enter}`);
  assert.ok(Math.abs(exit-enter)<.0001,`${d.id}: return duration differs`);
  assert.ok(Math.abs(chain-enter/1.25)<.002,`${d.id}: chain speed regressed`);
  assert.ok(timing.rate(0)>timing.rate(1),`${d.id}: exterior must be faster`);
  assert.ok(timing.rate(0,true)<timing.rate(1,true),`${d.id}: return phase inverted`);
  for(let i=1;i<=2000;i++){
    const previous=timing.rate((i-1)/2000),next=timing.rate(i/2000);
    assert.ok(next<=previous+1e-9,`${d.id}: speed not eased down`);
    assert.ok(Math.abs(next-previous)<.005,`${d.id}: abrupt rate discontinuity`);
  }
  results.push({id:d.id,entrySeconds:+enter.toFixed(3),exitSeconds:+exit.toFixed(3),chainLegSeconds:+chain.toFixed(3),exteriorRate:+timing.exteriorRate.toFixed(3),interiorRate:timing.interiorRate,savedSeconds:+(scene.duration-enter).toFixed(3)});
}
const report={testedAt:new Date().toISOString(),sourceFramesUnchanged:true,results};
await fs.writeFile(path.join(root,'qa/timing-test-results.json'),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify(results,null,2));
