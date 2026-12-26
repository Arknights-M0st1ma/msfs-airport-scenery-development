# Airfield lights and night scenes

## Assign each system an owner

For an integration or a mismatch, establish [which runway generates the lights](alignment.md) and which objects provide their visible equipment before tuning.

Use the [survey frame](survey.md). Per direction record evidence, extent, color, spacing, intensity, schedule, outages and native or custom control. Preserve working systems when uncertain. A dark photo cannot confirm absence.

| System if present | Check |
|---|---|
| Runway | Locate edge, centerline, threshold, end, touchdown zone, turn pad and guidance lights along one axis. Check remaining-distance colors and both faces of shared fixtures. |
| Taxi | Follow centerline tangents through bends and branches. Deduplicate junctions. Check holds, stop bars and edge coverage (often omnidirectional). Trace outages by segment beyond network flags. |
| Approach | Verify type, length, side rows, crossbars and flasher sequence per end. |
| Other aids | Check PAPI side, station, height, slope and live indications. Verify beacon, windsock, obstruction and weather lights separately. |

Check `LightPreset`, `EdgeLights`, `LightSupport`, `Vasi` and `ApproachLights` against [target SDK samples](sources.md). Test replacements in isolation before disabling native lights. Test switching, dimming and visibility response. Emissive housings alone cannot provide guidance.

## Align lights, supports and terrain

1. Record threshold, profile and terrain revision. Map each instance to end, station, signed offset, optical center, datum, support, preset and LODs. Distinguish predicted stock rows from observations. Check duplicates, coverage and exclusions.
2. Verify direction, horizontal and vertical sectors, masks, color, daylight boost, steady and flashing positions and timing. Check endpoint tangents, bidirectional beams and omnidirectional components individually.
3. Allow insets to follow grade. For fixed assemblies use one datum and `optical height = support elevation at lamp + preset vertical offset`. Subtract transformed local head offset from target to place the origin. Disable ground and slope snapping. Fit legs to ground. Separate lens depth offsets from height errors.
4. Compare exported heads, crossbars and feet in world space at each LOD against independent light records. Vary assumed ground height while holding optical planes fixed to expose AGL drift. Trace near, middle and far approach sightlines past lenses, supports, terrain and canopy. Record clearance and unknowns.
5. After grading, recheck burial, threshold plane and sightlines. Refit inset and elevated systems separately. Move plane, heads, crossbars and sources together across LODs. Refit legs to ground and verify neighboring rows, runways and navigation.

## Aim floodlights and light buildings

1. **Check the source path first.** Distinguish visible housing, emissive lens and actual light. Check native overlap, active scene roots, extension declarations, day/night switching, LODs and compiled bindings. Trace one beam to a known landmark through parent transforms and placement. Verify axis signs, angle units, XML vector order and separators. Check that lenses clear housings, simplified shells, floors and eaves.
2. **Design from receivers.** Survey base, grade, spacing, optical heights and visible heads. Keep measured structure. For uncertain heights compare alternatives within the silhouette, documenting estimates. Put a crossarm and brackets above the housings, recess the backing and place the emitter just ahead of the lens. Preserve optical poses across LODs. Remove fins and small fittings first. Multiple beams may share a head.
3. **Split the throw.** Use broad steep beams for nearby crews, narrower long beams toward stands, and diagonal or lateral overlap across gaps and outer stands. Aim shorter returns toward walls. Fill lanes, recesses and bridge shadows locally. Avoid aiming all beams outward. Check bridge stowed and docked, aircraft, vehicles, roof lips and terrain. Check both sides of each obstruction.
4. **Set aim before power.** For optical center `P`, target `T` and unit `D = normalize(T − P)`, downward tilt is `atan2(Py − Ty, horizontal run)`. At height `H`, intersect at `P + tD` for `t = (H − Py) / Dy > 0`. Skip parallel rays. Check cone edges using half the full angle and intersect actual grades on slopes. A higher mast changes incidence and distance as well as spread.
5. **Balance by zone.** Fix sample planes, normals, eye position and obstruction state across revisions. Include visible ground in the forward cockpit sector, service lane, overlap zones, equipment fronts and flanks, walls, letters, door recesses and a spill boundary. Restore missing directions where contribution is zero. For a dense array fit bounded gains to per-beam contributions, tie repeated groups and penalize bridge hotspots and spill. Recompute visibility after geometry or pose changes. Check dark tails and peak reflections independently.

### Facades and interiors

Use directional wall washes with enough normal incidence. Below the eaves aim separately at recessed doors, window bands and sign faces. Preserve lettering, UVs and night response through visible LODs. Keep glass transparent. Light the ceiling, floor and backing behind it. Separate room, soffit and bay masks. Author emission in linear space and encode emissive RGB textures as sRGB. Verify [compiled bindings and mips](models.md#material-production), day/night switches and daytime appearance. Leave unoccupied areas dark. Give offices, tower cab, hangars and entrances distinct responses. Emission controls surface visibility. Check actual spill with light sources.

### Compare mature lighting

Use existing matched observations of a well-lit installation with comparable stand distances and surfaces. Two failing sites make poor mutual brightness targets. Start with user observations and public showcase views for quality direction. Apply [rights before access](survey.md#rights-before-use) even to local files. Only with explicit permission for technical inspection compare documented or readable fields in aggregate. Never extract third-party assets. Log version, implementation, beam roles, approximate spacing and relative building response. Filter duplicate LOD records. Local node Y alone cannot establish AGL.

Calibrate a comparable work area at fixed exposure and settings. Compare dark ground, lit faces and signs against the same background. Vary one group at a time. Keep unknown exposure or different exporters qualitative. Raw intensity, emissive factors and cones over 180 degrees have no established conversion across these implementations.

## Floodlight tools

Copy [floodlights.json](../assets/floodlights.json) into the project. All dimensions, placements, powers, zones and angles are synthetic. Use [standard tool paths](tools.md).

```sh
python -B scripts/floodlights.py ../work/source/lighting.json --baseline ../work/source/previous.json
python -B scripts/floodlights.py ../work/source/lighting.json --out ../work/builds/racks
python -B scripts/floodlights.py ../work/source/lighting.json --check ../work/builds/racks
```

- **Fixture.** Use unique stable IDs. In Y-up metres, add `offset_m` to nominal mast height for each optical center. Targets are local to the base. First beam aims the physical head. Positive placement yaw rotates +Z toward +X about Y, then add `base_m`. Placements drive the calculation only. Reconcile actual scenery transforms separately.
- **Output.** Omit both output flags for analysis. `--out` creates two original glTF mast LODs, buffers and ModelInfo per design in a new folder. Omit `mast` for a light-only glTF to merge into owned art. Preserve active nodes and `extensionsUsed`. Use `--check` on the generated layout for root poses, light settings, LOD bindings and mast buffer sizes. Run [SDK resource checks](tools.md#sdk-inputs) separately. Inspect final geometry, occlusion and packed lights after integration.
- **Native configuration.** `ASOBO_macro_light` uses local +Z here. Set positive intensity, RGB, full directional cone in degrees, `day_night_cycle` true, symmetry off and flash and spin zero. No independent range or decay control was established in these builds. Do not invent extension fields.
- **Sampling.** Use explicit `points_m` or a grid from `origin_m` with step vectors and counts. Normals face the source. `occluders_m` are opaque scene-space min/max boxes. `--baseline` resamples earlier fixtures using the current zones and boxes. The proxy sums visible intensity times incidence cosine over squared distance with a smooth cone edge. It omits actual mesh shadows, color, exposure, glazing, reflections, engine culling and weather. Values are relative, never lux or screen brightness.
- **Readout.** Compare P10, median, P90, peak, unlit samples and blocked rays. Optional per-zone `min_p10` and `max_peak` use project-specific relative limits. Exit 1 flags a missed limit. Without limits, zero exit confirms computation only. The example deliberately leaves shadowed points for diagnosis.

## User night acceptance

Group [user checks](verification.md#simulator-and-flight-checks) by build, stand, aircraft, pose, time, weather, graphics and exposure. Start with the weakest stand and an overlap control. Let adaptation settle with the same cockpit eye, interior lights off and aircraft exterior lights off.

- **Cockpit.** Require readable lead-ins and stops, distinct crews, equipment, bridge head, service lane, entrance and airport name where visible. Check through turns for abrupt dropouts. Aircraft screens and instrument backlighting are aircraft systems.
- **Exterior.** Match direction and time. Inspect lane continuity, faces, lettering, window depth, dark gaps, clipped fuselage and bridge highlights, off-apron spill and near/far LOD changes. If only the cockpit is dark, isolate eye line, nose or glare shield, glass and exposure before changing power. Check wet or snowy glare, day washout and frame cost where affected.

### Field evidence

The user accepted overall night lighting on RJNW 0.5.27 and RJCB 10J (0.10.10). Earlier corrections to blocked sources, LODs and power left gaps between throws and weak vertical illumination. RJNW revised a rack height and separated near, long, cross and return beams plus emission masks. RJCB retained surveyed masts and fitted grouped directions around bridge shadows and recessed walls. These reports do not certify individual views, aircraft, weather or the generic template.

## Reproduce missing or excessive light

- Follow [simulator and flight checks](verification.md#simulator-and-flight-checks). Match aircraft, exterior lights, exposure, weather and time. Compare stock and candidate on each final and in both taxi directions at holds, connectors and stands. Check dusk, night, rain, fog and local snow for bleed, floating lights, dark patches, glare and wet reflections.
- Check active XML, load order, time, sector, offset, occlusion and preview markers. Toggle native lights, housings, projections, terrain and supplementary rows separately. Isolate daylight boost for glare and retest daytime fog.
- For one gap, verify spacing and intentional junction openings. If a compiled single-vertex row stays invisible in sector, trial a two-vertex directional row with a local exclusion at the helper point. Verify hardware, neighbors and reverse view for extras. Limit conclusions to that setup.
