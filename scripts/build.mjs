import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
await fs.mkdir(path.join(root,'public/compiled'),{recursive:true});
await build({absWorkingDir:root,entryPoints:['src/main.tsx'],bundle:true,minify:true,sourcemap:true,format:'esm',target:'es2022',outfile:'public/compiled/artifact.js',jsx:'automatic',define:{'process.env.NODE_ENV':'"production"'},logLevel:'info'});
await fs.rm(path.join(root,'dist'),{recursive:true,force:true,maxRetries:8,retryDelay:250});
await fs.cp(path.join(root,'public'),path.join(root,'dist'),{recursive:true});
// Drop-in for the Giga Mines website: copy the contents of website-public/ into the site's public/ folder. The site's
// existing iframe (src="/Giga_Mines_Embed.html") then loads this tour; its files live in public/campus-tour/.
const site=path.join(root,'website-public');
await fs.rm(site,{recursive:true,force:true,maxRetries:8,retryDelay:250});
await fs.mkdir(site,{recursive:true});
await fs.cp(path.join(root,'dist'),path.join(site,'campus-tour'),{recursive:true,filter:src=>!/\.map$|demo\.html$/.test(src)});
const page=(await fs.readFile(path.join(root,'dist/index.html'),'utf8')).replace('<head>','<head><base href="campus-tour/">');
await fs.writeFile(path.join(site,'Giga_Mines_Embed.html'),page);
console.log('Portable artifact built: '+path.join(root,'dist'));
console.log('Website drop-in built: '+site);
