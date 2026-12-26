# Airfield integration

Use on first integration, after changing a shared frame, runway, exclusions or aid ownership, and on reported drift. During research, collect controls, dates, conflicts and unknowns for handoff. Leave implementation and runtime checks to their assigned phase.

## Account for each layer

1. Identify the actual loaded package, version, link target, duplicate copies, nav cycle and known stock or injected layers. Record unknown runtime state. A correct source file can coexist with a different loaded facility.
2. Use [ownership](../assets/ownership.csv) for the affected layers and [facilities](../assets/facilities.csv) for each end or installation. Give the runway definition, paint, pavement, starts, taxi drawing, generated lights, custom emitters, physical supports, wind indicators and radio signals separate rows when owners differ. Record the expected count, what remains, what is replaced, rollback and a nearby feature that must survive.
3. Check inheritance explicitly. An inherited runway or `RunwayAlias` can drive lights independently of a custom mesh. A transparent runway may still generate lights and markings. Check alias resolution, `DeleteAirport` flags, automatic paint, approach presets and custom rows together. Prefer the working owner. If the evidence calls for explicit replacement, verify lengths, displaced thresholds, grades, starts, hold links, both directions and existing navigation references before switching. Preserve intentional offsets and working frequencies, identifiers and procedures.
4. Separate airport records from library objects, generated structures, vegetation, imagery and injections. Match exclusion class and actual placement anchor, including remote origins. Inspect intersection with protected features. Apply the smallest supported change and test both removal and survival. Never infer blanket exclusion from a white surface, duplicated stripe or lone tower. Check [material and drawing causes](surfaces.md#exclusion-tests) too.

## Measure before moving

- Establish a dated [survey frame](survey.md#horizontal-control). Distinguish landing thresholds from physical pavement ends, stopways, blast pads, runway center and simulator starts. Work in metres and true bearings. Verify handedness independently for local, SDK, glTF and geographic axes. Derive the geometry center and relevant length from the physical definition when thresholds are displaced.
- Overlay both thresholds, midfield, both edges, each extension and an independent off-axis feature. Sample actual transformed paint vertices, projected origins and heading precision, runway-derived axes, support heads and emitters separately. Compare at the same stations. Mark generated positions as predictions. Compare the same build's package records where authorized and readable. Preserve unknowns if compilation hides a layer.
- A nearly constant signed shift **in one common frame** suggests translation or a second owner. A changing residual suggests orientation, scale, projection or quantization. A one-end jump suggests displacement or reference origin. These are leads. Confirm with a second independent control. Avoid tuning individual lamps to perspective screenshots. Compare a parked aircraft datum, nosewheel and door separately from the painted stop.

## Identify the actual aid

- **PAPI or VASI.** Record the system, approach side looking inward, station from the applicable threshold, signed offset and whether the observation is a pad, nearest unit, row center or optical origin. Check SDK `Vasi` bias origin and sign per end. Convert threshold distances to runway-center offsets using that end's actual threshold and displacement. Verify any type-specific spacing limits. Measure terrain, light height and slope separately. MEHT is a threshold crossing reference. It cannot set the fixture height.
- **Approach.** Verify each end's documented system, including absence. Distinguish identification lights, circling aids, steady bars and flashers. Check center, crossbar span, sequence, visible supports, actual light definitions and altitude reference over land or water. Avoid duplicate stock and custom rows.
- **Windsocks.** Compare published indicator count with dated photos or pad evidence. Separate masts, anemometers and beacons. Record location, ground elevation, mounting, illumination and animation owner. Check targeted exclusions against each stock anchor and the intended replacement. Request a change-of-wind observation, night illumination and a nearby survivor check. A static model cannot establish a live wind response.

## Compare independent point sets

Run from the skill directory. Keep the two UTF-8 JSON inputs in the project. This synthetic strip points east. The point north of the strip is on the right when approaching from B.

```sh
python -B scripts/airfield_alignment.py controls.json observed.json
```

`controls.json` uses WGS84 latitude and longitude in degrees. For each end, measure along toward the other threshold, negative outside on final, and positive right looking inward. Derive tolerances from control uncertainty and operational clearance.

```json
{"thresholds":[[0,0],[0,0.01]],"points":[
  {"id":"a","end":"A","group":"threshold","along_m":0,"right_m":0,"tolerance_m":0.3,"source":"survey"},
  {"id":"b","end":"B","group":"threshold","along_m":0,"right_m":0,"tolerance_m":0.3,"source":"survey"},
  {"id":"sock","end":"B","group":"wind","along_m":111.32,"right_m":55.29,"tolerance_m":0.5,"source":"pad"}
]}
```

`observed.json` must contain one measured or reconstructed point per ID, including both threshold origins and a lateral control beyond tolerance. Record the actual source of each point. Distinct names alone cannot establish independence.

```json
{"points":[
  {"id":"a","lat_lon":[0,0],"source":"export"},
  {"id":"b","lat_lon":[0,0.01],"source":"export"},
  {"id":"sock","lat_lon":[0.0005,0.009],"source":"package"}
]}
```

Exit 0 means supplied horizontal comparisons passed, 1 indicates excess error and 2 indicates invalid input. Retain signed longitudinal and lateral errors by group and end, an annotated plan view and the worst point. Check inventory completeness, vertical alignment, signal ownership and loaded behavior separately.

## Close the report

Keep [regression evidence](verification.md) for both directions, a surviving neighbor and the unchanged navigation reference. Separate source, compiled, installed and observed results. For unresolved runtime conflicts request matched user views of the active variant, day and night, and a controlled layer comparison when needed. Keep the simulator launch limits in [SKILL.md](../SKILL.md).
