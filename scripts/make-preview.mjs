// Builds a preview copy of dist/ in factory/v9-journey/candidate-dist, optionally without some destinations
// (for a journey whose final render has not landed yet):
//   node campus-artifact/scripts/make-preview.mjs [--hide quality,warehouse]
// A hidden destination loses its label, menu entry, building outline and asset files, so nothing can request it.
// Serve the result with the "campus-artifact-candidate" launch configuration (port 8775).
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const out=path.resolve(root,'../factory/v9-journey/candidate-dist');
const i=process.argv.indexOf('--hide');
const hide=new Set(i>0?process.argv[i+1].split(',').filter(Boolean):[]);
await fs.rm(out,{recursive:true,force:true,maxRetries:8,retryDelay:250});
await fs.cp(path.join(root,'dist'),out,{recursive:true,filter:src=>{
  const name=path.basename(src);
  return !/\.map$|^demo\.html$/.test(name)&&![...hide].some(id=>name.startsWith(id+'-'));
}});
for(const file of ['content.json','assets/scene.json']){
  const p=path.join(out,file),data=JSON.parse(await fs.readFile(p,'utf8'));
  data.destinations=data.destinations.filter(d=>!hide.has(d.id));
  await fs.writeFile(p,JSON.stringify(data,null,1));
}
const page=path.join(out,'index.html');
await fs.writeFile(page,(await fs.readFile(page,'utf8')).replace(/<title>[^<]*<\/title>/,'<title>Giga Campus Preview</title>'));
const files=[];
const walk=async d=>{for(const e of await fs.readdir(d,{withFileTypes:true})){const p=path.join(d,e.name);if(e.isDirectory())await walk(p);else files.push([path.relative(out,p).split(path.sep).join('/'),(await fs.stat(p)).size])}};
await walk(out);
console.log(`Preview built: ${out} (${files.length} files, ${(files.reduce((a,[,s])=>a+s,0)/1e6).toFixed(1)} MB)`+(hide.size?`, hiding ${[...hide].join(', ')}`:''));
