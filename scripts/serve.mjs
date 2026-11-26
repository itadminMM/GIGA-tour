import http from 'node:http';
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
// Usage: node scripts/serve.mjs [folder] [port]   (defaults: dist/ on 8774)
const root=path.resolve(process.argv[2]||path.join(path.dirname(fileURLToPath(import.meta.url)),'../dist'));
const port=Number(process.argv[3]||process.env.PORT||8774);
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.json':'application/json','.png':'image/png','.webp':'image/webp','.jpg':'image/jpeg','.mp4':'video/mp4','.map':'application/json','.svg':'image/svg+xml'};
http.createServer(async(req,res)=>{
  try{
    const pathname=decodeURIComponent(new URL(req.url,'http://localhost').pathname);
    const file=path.resolve(root,'.'+(pathname==='/'?'/index.html':pathname));
    if(!file.startsWith(root+path.sep)){res.writeHead(403);return res.end('Forbidden')}
    const bytes=await fs.readFile(file);
    const headers={'Content-Type':mime[path.extname(file)]||'application/octet-stream','Accept-Ranges':'bytes','Cache-Control':'no-cache'};
    // Browsers fetch and seek video with byte ranges, as any static host serves them.
    const range=/^bytes=(\d*)-(\d*)$/.exec(req.headers.range||'');
    if(range){
      const start=range[1]?Number(range[1]):bytes.length-Number(range[2]);
      const end=range[1]&&range[2]?Math.min(Number(range[2]),bytes.length-1):bytes.length-1;
      if(start>=bytes.length||start>end){res.writeHead(416,{'Content-Range':`bytes */${bytes.length}`});return res.end()}
      res.writeHead(206,{...headers,'Content-Range':`bytes ${start}-${end}/${bytes.length}`,'Content-Length':end-start+1});
      return res.end(req.method==='HEAD'?undefined:bytes.subarray(start,end+1));
    }
    res.writeHead(200,{...headers,'Content-Length':bytes.length});
    res.end(req.method==='HEAD'?undefined:bytes);
  }catch{res.writeHead(404);res.end('Not found')}
}).listen(port,'127.0.0.1',()=>console.log(`Local: http://localhost:${port}/`));
