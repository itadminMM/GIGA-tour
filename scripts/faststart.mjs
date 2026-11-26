// Moves an MP4's 'moov' index in front of its media data so browsers can start playback before the whole
// file has arrived (what FFmpeg's -movflags +faststart does). Blender's encoder writes the index at the end.
// Usage: node scripts/faststart.mjs file.mp4 [more.mp4 ...]   (files are rewritten in place)
import fs from 'node:fs';

function atoms(buf,start,end){
  const list=[];let at=start;
  while(at+8<=end){
    let size=buf.readUInt32BE(at),header=8;const type=buf.toString('latin1',at+4,at+8);
    if(size===1){size=Number(buf.readBigUInt64BE(at+8));header=16}
    else if(size===0)size=end-at;
    if(size<header||at+size>end)throw new Error(`Malformed atom '${type}' at ${at}`);
    list.push({type,start:at,size,header});at+=size;
  }
  return list;
}
const CONTAINERS=new Set(['moov','trak','mdia','minf','stbl','edts','dinf','mvex','udta']);
// Chunk offsets in stco/co64 point into mdat, which moves forward by the size of the moved index.
function shiftOffsets(buf,start,end,delta){
  for(const a of atoms(buf,start,end)){
    const body=a.start+a.header;
    if(CONTAINERS.has(a.type))shiftOffsets(buf,body,a.start+a.size,delta);
    else if(a.type==='stco'){
      const n=buf.readUInt32BE(body+4);
      for(let i=0;i<n;i++){const p=body+8+i*4,v=buf.readUInt32BE(p)+delta;if(v>0xffffffff)throw new Error('Offset overflow; re-encode smaller');buf.writeUInt32BE(v,p)}
    }else if(a.type==='co64'){
      const n=buf.readUInt32BE(body+4);
      for(let i=0;i<n;i++){const p=body+8+i*8;buf.writeBigUInt64BE(buf.readBigUInt64BE(p)+BigInt(delta),p)}
    }
  }
}
for(const file of process.argv.slice(2)){
  const buf=fs.readFileSync(file);const top=atoms(buf,0,buf.length);
  const moovIndex=top.findIndex(a=>a.type==='moov'),mdatIndex=top.findIndex(a=>a.type==='mdat');
  if(moovIndex<0||mdatIndex<0){console.log(`${file}: no moov/mdat, skipped`);continue}
  if(moovIndex<mdatIndex){console.log(`${file}: already fast-start`);continue}
  const moov=Buffer.from(buf.subarray(top[moovIndex].start,top[moovIndex].start+top[moovIndex].size));
  shiftOffsets(moov,8,moov.length,moov.length);
  const parts=[];
  top.forEach((a,i)=>{if(i===mdatIndex)parts.push(moov);if(i!==moovIndex)parts.push(buf.subarray(a.start,a.start+a.size))});
  const out=Buffer.concat(parts);
  if(out.length!==buf.length)throw new Error(`${file}: size changed`);
  fs.writeFileSync(file,out);console.log(`${file}: index moved to front (${moov.length} bytes)`);
}
