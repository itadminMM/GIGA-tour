# Acceptance gate

Originally set on 25 October 2026 for the first refining-hall draft. Updated on 27 October 2026 for the six-destination campus update and the client's interior detail review. Tightened on 28 October 2026 at the client's request: the earlier gate passed builds with visible proportion errors, so the review is now an exhaustive realism audit and any visible defect fails it.

Scope: the live embed's six destinations (R&D, QA/QC, Operations & People, Mechanical Processing, Chemical Processing, Warehousing), each with a controlled journey from the shared campus overview to one eye-level interior frame, in a reusable website package. The goal is a model realistic enough to use as the client's campus visual.

## Pass rule

A build passes only when **all three** hold:

1. Every hard check below passes. One failed hard check fails the build, whatever the score.
2. The score is **at least 90/100**.
3. The reviewer's defect list contains no item visible at normal viewing size in a final interior frame, an entrance or the overview.

Scores are the independent reviewer's judgment, not external certification.

| Category | Weight |
| --- | ---: |
| Interior realism, proportions and eye-level composition | 35 |
| Spatial and transition continuity | 20 |
| Controlled navigation and reliability | 20 |
| Portable embedding and editability | 15 |
| Responsive behavior, accessibility and performance | 10 |

### Scoring caps

The reviewer applies these caps before adding up the score:

- A visible proportion error (anything that reads oversized or undersized next to its neighbours) caps the realism category at 20/35.
- A floating, sunk, intersecting or left-behind object in any final interior frame caps the realism category at 20/35.
- A placeholder that reads as unfinished caps the realism category at 25/35. Examples: a blank untextured block, a stick standing in for an instrument, a cube standing in for a vehicle load.
- Any defect of these kinds the client has already reported, still present in the build, caps the total at 70.

## Hard checks

### Navigation and package

- Overview -> each interior -> overview works repeatedly, and so do moves between buildings.
- Every final composition is at eye level (camera 1.6-1.7 m above the floor it looks across), framed with a natural 35 mm lens rather than a wide angle that stretches near equipment and shrinks far equipment (client review, 28 October), with fixed controlled movement and a closed roof.
- The camera does not cross solid walls, roofs or equipment. A change of media must not produce an obvious geometric jump or black flash.
- The model and its dependencies load from the package, with no private absolute paths or remote runtime dependencies.
- A separate host page successfully embeds the artifact; host-page styling and scrolling remain independent.
- The handoff includes editable source, build instructions, source assets and a static deployment folder.
- The mobile layout retains usable navigation and a legible, unclipped view.
- Keyboard access, focus visibility, return/Escape and reduced-motion behavior work.
- Loading and unavailable-video states remain useful and recoverable.

### Realism audit (client reviews, 27-28 October)

Each applies to every final interior frame, to every entrance, to the overview and to what the camera passes on the way in.

- **Real-world proportions, measured.** `scene-source/proportion_audit.py` reports no visible object out of its real-world range. Reference sizes include: a 200 L drum 0.88 m tall and 0.58 m across, an IBC 1.0-1.2 m, a pallet load about 1.2 x 1.0 m, a desk top 0.72-0.78 m, an office chair up to 1.4 m, a desk monitor about 0.6 m wide, a lab worktop 0.85-0.95 m, a lab stool seat about 0.38 m, a gooseneck faucet under 0.45 m, a microscope under 0.6 m, a filter-press plate up to 2.5 m, a fume hood 2.1-2.8 m with the sash opening at bench height, and a handrail 0.9-1.3 m. The reviewer also judges proportions by eye: nothing may read oversized or undersized next to its neighbours or the doors, even if the audit has no rule for it.
- **Nothing floats, sinks or is left behind.** Every object stands on the floor, a bench or a slab, or is fixed to a wall, column, post or ceiling. Nothing hangs in mid-air or sits buried in a floor or cabinet. Small parts (lamps, buttons, vents, labels, cursors) stay on the equipment they belong to.
- **Nothing intersects.** No phone, keyboard, pipe, rail or other item cuts into another object.
- **Nothing reads as a placeholder.** Equipment, vehicles and loads look like what they are, with no blank blocks, no sticks standing in for instruments, and no cubes standing in for loads.
- **No unfinished openings.** Doorways read as doors (frames, shutters or parked door leaves). Slab edges, voids and stairwells have balustrades. Pipes end at equipment, a floor sleeve or a flange; none ends in mid-air. There are no holes in walls or ceilings that show raw structure or sky.
- **One name per building.** Each building carries a single exterior name sign, reading the name the site menu uses. No building has a second, competing name.
- **No blank or see-through screens.** Every display shows content or a dark, off-state panel. Nothing in front of a monitor makes it read as a clear glass screen.
- **Floor markings read as paint.** Walkways and lines are continuous, flush and paired where a walkway is marked, never a lone stripe that reads as an object on the floor.
- **Spacing reads as a working facility.** Aisles, bench spacing and clearances around equipment are plausible for people and forklifts, and nothing is crammed in or marooned.
- **Lighting is believable, not just bright.** Light comes from visible fittings and windows, objects cast soft shadows and floors show light pools. A frame must not be evenly bright with no shadows. As a guide, interior frames sit at a mean display brightness of about 75-120/255, with almost no clipped highlights and a clear spread between shadow and lit areas.

## Evidence to record

- Run `scene-source/proportion_audit.py` and `scene-source/defect_scan.py` on the scene file that was rendered, and attach both outputs.
- Inspect every interior still and the overview at full resolution (2560 px), quadrant by quadrant, and list every defect found with its location.
- Inspect every 8th frame of each journey at full size, which is 24 frames per destination, plus every entrance and the first and last frame either side of each media hand-off.
- Render close-up probes of the main equipment in each interior (eye level, 3-6 m away) to judge detail and proportions that the final frames show too small.
- Compare each QA/QC and laboratory scene against the client's reference footage when it has been supplied.
- Exercise full forward and return journeys, building-to-building moves, repeated clicks, reduced motion and fallback.
- Inspect delivered files and run a build/type check.
- Review the same final package that is handed over, and repeat affected checks after fixes.

The reviewer works adversarially: the brief is to find what the client would find, not to confirm the build. A defect list with fewer than ten items for a six-building campus should be re-checked before it is reported.

Record limitations honestly. A screenshot cannot certify animation smoothness, and a resized desktop iframe cannot establish physical-phone performance. Unmeasured target-device behavior must not be described as verified.

## Scope boundary

The package presents illustrative interiors for a planned campus. It does not claim that the planned facility is surveyed, or that illustrative equipment is an engineered design.
