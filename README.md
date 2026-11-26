# Giga Mines campus tour

The updated version of the campus section on the Giga Mines website (`Giga_Mines_Embed.html`). It keeps the live embed's structure: an aerial campus with six labelled buildings and a bottom destination menu, in the same order and with the same text:

01 R&D · 02 QA/QC · 03 Operations & People · 04 Mechanical Processing · 05 Chemical Processing · 06 Warehousing

Clicking a building (its label, the building itself or its menu item) flies the camera down through that building's entrance to one composed eye-level view inside. "Campus" or Escape flies back out, and picking another building flies out and into the next.

Everything the visitor sees is rendered in Blender (Cycles, path-traced) rather than drawn live in the browser, so every frame keeps full lighting and material quality. The page only plays media: high-resolution stills for the resting views and short videos for the moves between them. Each video starts and ends on exactly the picture of the still it leaves and arrives at, so every swap lands on an identical image.

## Putting it on the website

### From GitHub Pages (recommended)

Every push to `main` builds the tour and publishes it on GitHub Pages (`.github/workflows/pages.yml`). Set it up once on github.com: open the repository's **Settings → Pages**, and under **Build and deployment → Source** choose **GitHub Actions**. The tour is then live at `https://<account>.github.io/<repository>/`, and every later push updates it within a few minutes.

On the campus page, embed it with the helper script, which sizes the frame and lets the page open a building (`tour.visit('chemical')`, `tour.reset()`):

```html
<div id="campus-tour"></div>
<script src="https://<account>.github.io/<repository>/embed.js"></script>
<script>const tour = GigaCampus.mount('#campus-tour');</script>
```

Or embed it with a plain iframe:

```html
<iframe src="https://<account>.github.io/<repository>/" title="Giga Mines campus tour" allow="fullscreen" loading="lazy"
  style="display:block;width:100%;height:min(76vw,800px);min-height:420px;border:0"></iframe>
```

The tour scrolls only its own menu, never the page around it.

### As files inside the website

`npm run build` writes `website-public/`. Copy its contents into the website's `public/` folder:

```
website-public/Giga_Mines_Embed.html   → replaces public/Giga_Mines_Embed.html
website-public/campus-tour/            → new folder public/campus-tour/
```

The site's existing `<iframe src="/Giga_Mines_Embed.html">` in `app/complex.tsx` then loads the new tour; no website code changes. The media come to about 165 MB, so the site's repository grows by that much (no single file is over 10.1 MB).

## Folder layout

| Path | What it is |
| --- | --- |
| `public/content.json` | All visible text: the six destinations (label, subtitle, description, capabilities) and the caption. Edit freely. |
| `public/assets/scene.json` | Which media to load, each building's label position and clickable outline. Written by `scripts/make-scene.mjs`. |
| `public/assets/*.jpg, *.mp4` | Stills (2560 and 1280 wide) and journeys (1080p and 720p) per destination. |
| `public/embed.js`, `public/demo.html` | Script for embedding on another page, and a host-page example. |
| `src/` | TypeScript + React: `journey.ts` plays the media, `main.tsx` is the interface, `style.css` the look (IBM Plex and the website's palette). |
| `scene-source/` | Blender scripts that produced the media (see below). |
| `dist/` | The tour as a standalone static site. |
| `website-public/` | The drop-in for the website, described above. |

## Build and preview

```bash
npm install
npm run build
npm run dev
```

`npm run dev` serves `dist/` at http://localhost:8774/ (`demo.html` shows it embedded in a host page). `npm run typecheck` runs the TypeScript checker.

## Behaviour

- The overview appears as soon as its still has loaded. A building's videos download only when a visitor shows interest in it (hovering or focusing its label, outline or menu item), so people who scroll past download no video.
- If a journey isn't ready within a few seconds, or cannot play, the view cross-fades instead and a short notice explains it.
- Visitors who prefer reduced motion (system setting or the in-page toggle) get a cross-fade between stills and download no video. `?fallback=1` forces that mode for testing.
- Phones show a centre-cropped band of the frame, numbered pins on the buildings and a scrollable menu; they load the 1280 px stills and 720p videos.
- The host page can drive it through `embed.js`: `tour.visit('chemical')`, `tour.reset()`, and `onStateChange(state, destination)`.

## Re-rendering the media (Blender 5.2)

Run from the project root (`Giga model/`). Which scene files are needed, and why, is in [scene-source/SOURCES.md](scene-source/SOURCES.md).

```bash
bash campus-artifact/scene-source/render_campus.sh                 # all six destinations
bash campus-artifact/scene-source/render_campus.sh warehouse       # or just some
```

For each destination the script clearance-checks the camera path, renders 192 frames, scans them for flashes or jumps, renders the interior still (and the shared overview once), encodes and fast-starts the videos, then exports stills, writes `scene.json` and builds. It stops at the first failed check. Delete `factory/v9-journey/<destination>/frames/` before re-rendering a journey; existing frames are skipped so an interrupted render can resume.

- `journey.py` holds the shared overview key and each destination's camera keys, entrance and exposure (`DESTINATIONS`). `--check` reports any move that crosses a surface or passes within 1 m of one; `--probe 0,96,191 --width 960` renders quick check frames; `--pick 0.5,0.5` names the object under a point of the final frame.
- To rebuild the scene file from the v8 review file: `blender -b factory/Giga_Mines_Realism_Review_v8.blend -P campus-artifact/scene-source/build_v9.py` (about 10 minutes).
- On an RTX 4060 laptop each journey takes 20–40 minutes; all six about 3 hours. Keep the computer awake while it runs.

## Limits

- The facility is proposed. Layouts, equipment and screens are illustrative, not an engineered design.
- The caption reads "Planned 40-acre campus", as the client confirmed on 2 November 2026; the modelled site measures 40.0 acres. The older live embed said 50 acres.
- Video smoothness was checked in desktop Chromium. Physical phones, Safari and Firefox were not tested.
