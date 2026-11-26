// Writes public/assets/scene.json from the rendered journeys' metadata (factory/v9-journey/<id>/journey.json):
// label anchors and clickable outlines come straight from the Blender cameras, so they always match the stills.
// Usage: node scripts/make-scene.mjs
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const journeys=path.resolve(root,'../factory/v9-journey');
const content=JSON.parse(fs.readFileSync(path.join(root,'public/content.json'),'utf8'));
const timing=JSON.parse(fs.readFileSync(path.join(root,'scene-source/playback-timing.json'),'utf8'));
const alt={
  research:'Eye-level view inside the R&D laboratory: black-topped benches with stirrers, glassware and researcher PCs, pilot reactor rigs and composition screens along the back wall.',
  quality:'Eye-level view inside the QA/QC laboratory: sampling benches with analysers, PCs, microscopes, balances and an inset sink, an ICP-OES station and sample storage along the rear wall.',
  people:'Eye-level view inside the operations control room: three rows of operator consoles with process monitors facing a video wall of large status displays.',
  mechanical:'Eye-level view inside the mechanical processing hall: enclosed shredders and conveyors along a ducted extraction line, with bulk bags of black mass on pallets.',
  chemical:'Eye-level view inside the chemical processing hall: stainless reaction vessels behind the Extraction Station, a marked bay of pilot filter presses.',
  warehouse:'Eye-level view inside the warehouse: blue pallet racking with bulk bags and cartons, and a forklift carrying a one-tonne bag of black mass along the aisle.',
};
const destinations=content.destinations.map(({id})=>{
  const j=JSON.parse(fs.readFileSync(path.join(journeys,id,'journey.json'),'utf8'));
  return {id,hotspot:j.hotspot,hall:j.hall,interiorStart:timing[id]?.interiorStart??.7,
    interior:{small:`${id}-1280.jpg`,large:`${id}-2560.jpg`},
    enter:{small:`${id}-enter-720.mp4`,large:`${id}-enter-1080.mp4`},
    exit:{small:`${id}-exit-720.mp4`,large:`${id}-exit-1080.mp4`},
    alt:alt[id]??''};
});
const scene={aspect:16/9,coverMinAspect:1.15,
  overview:{small:'overview-1280.jpg',large:'overview-2560.jpg'},
  overviewAlt:'Aerial view of the proposed Giga Mines campus at midday, with its six buildings labelled.',
  duration:8,timing:{exteriorRate:2,interiorRate:1},destinations};
fs.writeFileSync(path.join(root,'public/assets/scene.json'),JSON.stringify(scene,null,1)+'\n');
console.log('scene.json:',destinations.map(d=>`${d.id} @ ${d.hotspot.x},${d.hotspot.y}`).join(' | '));
